from enum import Enum
from pydantic import BaseModel, Field, StringConstraints, ConfigDict
from typing import List, Optional, Annotated
from datetime import datetime

# Supported Models
class SupportedModel(str, Enum):
    GPT_4O = "gpt-4o"
    GPT_4_TURBO = "gpt-4-turbo"
    CLAUDE_3_5 = "claude-3-5-sonnet"

# --- Tool Schemas ---

# Tool base schema
class ToolBase(BaseModel):
    name: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    description: Optional[str] = None

# Schema for creating a tool
class ToolCreate(ToolBase):
    pass

# Schema for updating a tool
class ToolUpdate(BaseModel):
    name: Optional[Annotated[str, StringConstraints(min_length=1, max_length=100)]] = None
    description: Optional[str] = None

# Schema for reading a tool
class Tool(ToolBase):
    id: int
    tenant_id: str
    created_at: datetime

    # Read data from the SQLAlchemy ORM object
    model_config = ConfigDict(from_attributes=True, extra="forbid")
    
# --- Agent Schemas ---

# Agent base schema
class AgentBase(BaseModel):
    name: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    role: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    description: Optional[str] = None

# Schema for creating an agent
class AgentCreate(AgentBase):
    tool_ids: List[int] = Field(default_factory=list)

# Schema for updating an agent
class AgentUpdate(BaseModel):
    name: Optional[Annotated[str, StringConstraints(min_length=1, max_length=100)]] = None
    role: Optional[Annotated[str, StringConstraints(min_length=1, max_length=100)]] = None
    description: Optional[str] = None
    tool_ids: Optional[List[int]] = None

# Schema for reading an agent
class Agent(AgentBase):
    id: int
    tenant_id: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    tools: List[Tool] = Field(default_factory=list)

    # Read data from the SQLAlchemy ORM object
    model_config = ConfigDict(from_attributes=True, extra="forbid")

# --- Execution Schemas ---

class AgentRunRequest(BaseModel):
    task: Annotated[str, StringConstraints(min_length=1)]
    model: SupportedModel = SupportedModel.GPT_4O  # Default

class AgentExecutionCreate(BaseModel):
    agent_id: int
    prompt: str
    model: str
    response: str

class AgentExecution(BaseModel):
    id: int
    tenant_id: str
    agent_id: int
    prompt: str
    model: str
    response: str
    created_at: datetime
    
    # Read data from the SQLAlchemy ORM object
    model_config = ConfigDict(from_attributes=True, extra="forbid")
