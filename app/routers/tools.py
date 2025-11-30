from fastapi import APIRouter, Depends, HTTPException, status, Header, Query
from sqlalchemy.orm import Session
from typing import List
from .. import crud, schemas, database

router = APIRouter(
    prefix="/tools",
    tags=["Tools"]
)

# Multi-Tenancy Simulation
# In a real app, this would decode a JWT.
# Here, we trust the 'x-tenant-id' header.
def get_tenant_id(x_tenant_id: str = Header(..., alias="x-tenant-id")):
    if not x_tenant_id:
        raise HTTPException(status_code=400, detail="x-tenant-id header is required")
    return x_tenant_id

@router.post("/", response_model=schemas.Tool)
def create_tool(
    tool: schemas.ToolCreate,
    db: Session = Depends(database.get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    try:
        return crud.create_tool(db=db, tool=tool, tenant_id=tenant_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

@router.get("/", response_model=List[schemas.Tool])
def read_tools(
    skip: int = 0,
    limit: int = Query(default=100, le=100),
    db: Session = Depends(database.get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    return crud.get_tools(db, tenant_id=tenant_id, skip=skip, limit=limit)

@router.get("/{tool_id}", response_model=schemas.Tool)
def read_tool(
    tool_id: int,
    db: Session = Depends(database.get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    db_tool = crud.get_tool(db, tool_id=tool_id, tenant_id=tenant_id)
    if db_tool is None:
        raise HTTPException(status_code=404, detail="Tool not found")
    return db_tool

@router.put("/{tool_id}", response_model=schemas.Tool)
def update_tool(
    tool_id: int,
    tool_update: schemas.ToolUpdate,
    db: Session = Depends(database.get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    try:
        db_tool = crud.update_tool(db, tool_id=tool_id, tool_update=tool_update, tenant_id=tenant_id)
        if db_tool is None:
            raise HTTPException(status_code=404, detail="Tool not found")
        return db_tool
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

@router.delete("/{tool_id}", response_model=schemas.Tool)
def delete_tool(
    tool_id: int,
    db: Session = Depends(database.get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    db_tool = crud.delete_tool(db, tool_id=tool_id, tenant_id=tenant_id)
    if db_tool is None:
        raise HTTPException(status_code=404, detail="Tool not found")
    return db_tool
