from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from . import models, schemas

# --- Tool Logic ---

def get_tool(db: Session, tool_id: int, tenant_id: str):
    return db.query(models.Tool).filter(
        models.Tool.id == tool_id, 
        models.Tool.tenant_id == tenant_id
    ).first()

def get_tools(db: Session, tenant_id: str, skip: int = 0, limit: int = 100, agent_name: Optional[str] = None):
    safe_limit = min(limit, 100)
    query = db.query(models.Tool).filter(models.Tool.tenant_id == tenant_id)
    
    if agent_name:
        # Filter by Agent Name
        query = query.join(models.Tool.agents).filter(models.Agent.name == agent_name)
        
    return query.order_by(models.Tool.id.desc()).offset(skip).limit(safe_limit).all()

def create_tool(db: Session, tool: schemas.ToolCreate, tenant_id: str):
    try:
        db_tool = models.Tool(**tool.model_dump(), tenant_id=tenant_id)
        db.add(db_tool)
        db.commit()
        db.refresh(db_tool)
        return db_tool
    except IntegrityError:
        db.rollback()
        # In a real app, we might raise a custom exception here to be caught by the router
        # and returned as a 409 Conflict. For now, re-raising letting FastAPI handle it is acceptable.
        raise ValueError("A tool with this name already exists for this tenant.")
    except SQLAlchemyError as e:
        db.rollback()
        raise e

def update_tool(db: Session, tool_id: int, tool_update: schemas.ToolUpdate, tenant_id: str):
    # Fetch existing
    db_tool = get_tool(db, tool_id, tenant_id)
    if not db_tool:
        return None
    
    try:
        # Update fields if provided
        update_data = tool_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_tool, key, value)
            
        db.commit()
        db.refresh(db_tool)
        return db_tool
    except IntegrityError:
        db.rollback()
        raise ValueError("A tool with this name already exists.")
    except SQLAlchemyError as e:
        db.rollback()
        raise e

def delete_tool(db: Session, tool_id: int, tenant_id: str):
    db_tool = get_tool(db, tool_id, tenant_id)
    if not db_tool:
        return None
        
    try:
        db.delete(db_tool)
        db.commit()
        return db_tool
    except SQLAlchemyError as e:
        db.rollback()
        raise e

# --- Agent Logic ---

def get_agent(db: Session, agent_id: int, tenant_id: str):
    return db.query(models.Agent).filter(
        models.Agent.id == agent_id,
        models.Agent.tenant_id == tenant_id
    ).first()

def get_agents(db: Session, tenant_id: str, skip: int = 0, limit: int = 100, tool_name: Optional[str] = None):
    safe_limit = min(limit, 100)
    query = db.query(models.Agent).filter(models.Agent.tenant_id == tenant_id)
    
    if tool_name:
        # Filter by Tool Name
        query = query.join(models.Agent.tools).filter(models.Tool.name == tool_name)
        
    return query.order_by(models.Agent.id.desc()).offset(skip).limit(safe_limit).all()

def create_agent(db: Session, agent: schemas.AgentCreate, tenant_id: str):
    try:
        # Create the agent object
        db_agent = models.Agent(
            name=agent.name,
            role=agent.role,
            description=agent.description,
            tenant_id=tenant_id
        )
        
        # Handle Tool relationships
        if agent.tool_ids:
            tools = db.query(models.Tool).filter(
                models.Tool.id.in_(agent.tool_ids),
                models.Tool.tenant_id == tenant_id
            ).all()

            if len(tools) != len(agent.tool_ids):
                raise ValueError("One or more tool IDs provided do not exist or belong to another tenant.")
            
            db_agent.tools = tools

        db.add(db_agent)
        db.commit()
        db.refresh(db_agent)
        return db_agent
    except IntegrityError:
        db.rollback()
        raise ValueError("An agent with this name already exists for this tenant.")
    except Exception as e:
        db.rollback()
        raise e

def update_agent(db: Session, agent_id: int, agent_update: schemas.AgentUpdate, tenant_id: str):
    db_agent = get_agent(db, agent_id, tenant_id)
    if not db_agent:
        return None

    try:
        # Handle standard fields
        update_data = agent_update.model_dump(exclude_unset=True)
        
        # Handle Tools relationship separately
        if "tool_ids" in update_data:
            tool_ids = update_data.pop("tool_ids")

            # Case 1: Explicit None passed (ignore/do nothing)
            if tool_ids is None:
                pass
            # Case 2: Empty list passed (remove all tools)
            elif len(tool_ids) == 0:
                db_agent.tools = []
            else:
                # Validate tools belong to tenant
                tools = db.query(models.Tool).filter(
                    models.Tool.id.in_(tool_ids),
                    models.Tool.tenant_id == tenant_id
                ).all()

                if len(tools) != len(tool_ids):
                    raise ValueError("One or more tool IDs provided do not exist or belong to another tenant.")
                
                db_agent.tools = tools

        # Update remaining fields
        for key, value in update_data.items():
            setattr(db_agent, key, value)

        db.commit()
        db.refresh(db_agent)
        return db_agent
    except IntegrityError:
        db.rollback()
        raise ValueError("An agent with this name already exists.")
    except Exception as e:
        db.rollback()
        raise e

def delete_agent(db: Session, agent_id: int, tenant_id: str):
    db_agent = get_agent(db, agent_id, tenant_id)
    if not db_agent:
        return None
        
    try:
        db.delete(db_agent)
        db.commit()
        return db_agent
    except SQLAlchemyError as e:
        db.rollback()
        raise e

# --- Execution Logic ---

def create_execution(db: Session, execution: schemas.AgentExecutionCreate, tenant_id: str):
    try:
        db_execution = models.AgentExecution(
            **execution.model_dump(),
            tenant_id=tenant_id
        )
        db.add(db_execution)
        db.commit()
        db.refresh(db_execution)
        return db_execution
    except Exception as e:
        db.rollback()
        raise e

def get_agent_executions(db: Session, agent_id: int, tenant_id: str, skip: int = 0, limit: int = 100):
    safe_limit = min(limit, 100)
    return db.query(models.AgentExecution).filter(
                 models.AgentExecution.agent_id == agent_id,
                 models.AgentExecution.tenant_id == tenant_id
            ).order_by(
                 models.AgentExecution.created_at.desc(), models.AgentExecution.id.desc()
            ).offset(skip).limit(safe_limit).all()
