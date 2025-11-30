from sqlalchemy import Column, Integer, ForeignKey, Table, Text, DateTime, UniqueConstraint
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.sql import func
from .database import Base
from typing import List, Optional
from datetime import datetime

# Association table for agents and tools
agent_tool_association = Table(
    "agent_tools",
    Base.metadata,
    Column("agent_id", Integer, ForeignKey("agents.id", ondelete="CASCADE"), primary_key=True),
    Column("tool_id", Integer, ForeignKey("tools.id", ondelete="CASCADE"), primary_key=True)
)

class Agent(Base):
    __tablename__ = "agents"
    # Enforce unique names per tenant
    __table_args__ = (UniqueConstraint('tenant_id', 'name', name='_agent_tenant_name_uc'),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    # Used for tenant isolation 
    tenant_id: Mapped[str] = mapped_column(index=True, nullable=False)

    name: Mapped[str] = mapped_column(index=True)
    role: Mapped[str] = mapped_column()
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Timestamps for auditing
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=True)

    # Relationship to tools
    tools: Mapped[List["Tool"]] = relationship(
        secondary=agent_tool_association, 
        back_populates="agents",
        # Passive deletes ensures SQLAlchemy doesn't try to issue extra DELETE statements
        passive_deletes=True,
        lazy="selectin"
    )

class Tool(Base):
    __tablename__ = "tools"
    # Enforce unique names per tenant
    __table_args__ = (UniqueConstraint('tenant_id', 'name', name='_tool_tenant_name_uc'),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    # Used for tenant isolation 
    tenant_id: Mapped[str] = mapped_column(index=True, nullable=False)
    
    name: Mapped[str] = mapped_column(index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Timestamps for auditing
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationship to agents
    agents: Mapped[List["Agent"]] = relationship(
        secondary=agent_tool_association, 
        back_populates="tools",
        # Passive deletes ensures SQLAlchemy doesn't try to issue extra DELETE statements
        passive_deletes=True,
        lazy="selectin"
    )

# History of agents executions
class AgentExecution(Base):
    __tablename__ = "agent_executions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    tenant_id: Mapped[str] = mapped_column(index=True, nullable=False)
    agent_id: Mapped[int] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"))
    
    prompt: Mapped[str] = mapped_column(Text)
    model: Mapped[str] = mapped_column()
    response: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    agent: Mapped["Agent"] = relationship("Agent", lazy="selectin")
