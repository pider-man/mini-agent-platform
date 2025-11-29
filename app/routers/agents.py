from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from typing import List
from .. import crud, schemas, database

router = APIRouter(
    prefix="/agents",
    tags=["Agents"]
)

# Multi-Tenancy Simulation
# In a real app, this would decode a JWT.
# Here, we trust the 'x-tenant-id' header.
def get_tenant_id(x_tenant_id: str = Header(..., alias="x-tenant-id")):
    if not x_tenant_id:
        raise HTTPException(status_code=400, detail="x-tenant-id header is required")
    return x_tenant_id

@router.post("/", response_model=schemas.Agent)
def create_agent(
    agent: schemas.AgentCreate,
    db: Session = Depends(database.get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    try:
        return crud.create_agent(db=db, agent=agent, tenant_id=tenant_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.get("/", response_model=List[schemas.Agent])
def read_agents(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(database.get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    return crud.get_agents(db, tenant_id=tenant_id, skip=skip, limit=limit)

@router.get("/{agent_id}", response_model=schemas.Agent)
def read_agent(
    agent_id: int,
    db: Session = Depends(database.get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    db_agent = crud.get_agent(db, agent_id=agent_id, tenant_id=tenant_id)
    if db_agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    return db_agent

@router.put("/{agent_id}", response_model=schemas.Agent)
def update_agent(
    agent_id: int,
    agent_update: schemas.AgentUpdate,
    db: Session = Depends(database.get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    try:
        db_agent = crud.update_agent(db, agent_id=agent_id, agent_update=agent_update, tenant_id=tenant_id)
        if db_agent is None:
            raise HTTPException(status_code=404, detail="Agent not found")
        return db_agent
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.delete("/{agent_id}", response_model=schemas.Agent)
def delete_agent(
    agent_id: int,
    db: Session = Depends(database.get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    db_agent = crud.delete_agent(db, agent_id=agent_id, tenant_id=tenant_id)
    if db_agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    return db_agent
