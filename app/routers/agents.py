from fastapi import APIRouter, Depends, HTTPException, status, Header, Query
from sqlalchemy.orm import Session
from typing import List
from .. import crud, schemas, database, services
from ..limiter import RateLimiter

router = APIRouter(
    prefix="/agents",
    tags=["Agents"]
)

# Allow 5 requests per minute per tenant
limiter = RateLimiter(max_calls=5, time_window=60)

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
    limit: int = Query(default=100, le=100),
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

@router.post("/{agent_id}/run", response_model=schemas.AgentExecution)
def run_agent(
    agent_id: int,
    run_request: schemas.AgentRunRequest,
    db: Session = Depends(database.get_db),
    tenant_id: str = Depends(get_tenant_id),
    _ = Depends(limiter)
):
    # 1. Fetch the Agent (and ensure it belongs to the tenant)
    agent = crud.get_agent(db, agent_id=agent_id, tenant_id=tenant_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    # 2. Convert DB Models -> Pydantic Schemas
    tool_schemas = [schemas.Tool.model_validate(t) for t in agent.tools]

    # 3. Generate the Prompt using the Service
    prompt = services.MockLLMService.generate_prompt(
        agent_name=agent.name,
        agent_role=agent.role,
        tools=tool_schemas,
        user_input=run_request.task
    )

    # 4. Call the Mock LLM
    response_text = services.MockLLMService.call_llm(
        prompt=prompt,
        model=run_request.model
    )

    # 5. Save the execution to DB
    execution_data = schemas.AgentExecutionCreate(
        agent_id=agent.id,
        prompt=prompt,
        model=run_request.model,
        response=response_text
    )
    return crud.create_execution(db=db, execution=execution_data, tenant_id=tenant_id)

@router.get("/{agent_id}/history", response_model=List[schemas.AgentExecution])
def get_agent_history(
    agent_id: int,
    skip: int = 0,
    limit: int = Query(default=100, le=100),
    db: Session = Depends(database.get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    # Ensure agent exists and belongs to tenant
    agent = crud.get_agent(db, agent_id=agent_id, tenant_id=tenant_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
        
    return crud.get_agent_executions(db, agent_id=agent_id, tenant_id=tenant_id, skip=skip, limit=limit)
