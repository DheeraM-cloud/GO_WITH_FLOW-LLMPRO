from sqlalchemy import Column, Integer, String, Text, JSON, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class Workflow(Base):
    __tablename__ = "workflows"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    components = relationship("WorkflowComponent", back_populates="workflow", cascade="all, delete-orphan")
    connections = relationship("WorkflowConnection", back_populates="workflow", cascade="all, delete-orphan")

class WorkflowComponent(Base):
    __tablename__ = "workflow_components"
    
    id = Column(Integer, primary_key=True, index=True)
    workflow_id = Column(Integer, ForeignKey("workflows.id"), nullable=False)
    component_type = Column(String(100), nullable=False)  # user_query, knowledge_base, llm_engine, output
    position_x = Column(Integer, nullable=False)
    position_y = Column(Integer, nullable=False)
    configuration = Column(JSON, nullable=True)  # Component-specific settings
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    workflow = relationship("Workflow", back_populates="components")
    source_connections = relationship("WorkflowConnection", foreign_keys="WorkflowConnection.source_component_id", back_populates="source_component")
    target_connections = relationship("WorkflowConnection", foreign_keys="WorkflowConnection.target_component_id", back_populates="target_component")

class WorkflowConnection(Base):
    __tablename__ = "workflow_connections"
    
    id = Column(Integer, primary_key=True, index=True)
    workflow_id = Column(Integer, ForeignKey("workflows.id"), nullable=False)
    source_component_id = Column(Integer, ForeignKey("workflow_components.id"), nullable=False)
    target_component_id = Column(Integer, ForeignKey("workflow_components.id"), nullable=False)
    connection_type = Column(String(100), nullable=False, default="default")  # default, conditional, etc.
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    workflow = relationship("Workflow", back_populates="connections")
    source_component = relationship("WorkflowComponent", foreign_keys=[source_component_id], back_populates="source_connections")
    target_component = relationship("WorkflowComponent", foreign_keys=[target_component_id], back_populates="target_connections")
