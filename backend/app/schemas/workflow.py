from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

# Workflow Schemas
class WorkflowCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None

class WorkflowUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    is_active: Optional[bool] = None

class WorkflowResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

# Workflow Component Schemas
class WorkflowComponentCreate(BaseModel):
    component_type: str = Field(..., pattern="^(user_query|knowledge_base|llm_engine|output)$")
    position_x: int
    position_y: int
    configuration: Optional[Dict[str, Any]] = None

class WorkflowComponentUpdate(BaseModel):
    position_x: Optional[int] = None
    position_y: Optional[int] = None
    configuration: Optional[Dict[str, Any]] = None

class WorkflowComponentResponse(BaseModel):
    id: int
    workflow_id: int
    component_type: str
    position_x: int
    position_y: int
    configuration: Optional[Dict[str, Any]]
    created_at: datetime
    
    class Config:
        from_attributes = True

# Workflow Connection Schemas
class WorkflowConnectionCreate(BaseModel):
    source_component_id: int
    target_component_id: int
    connection_type: str = Field(default="default", pattern="^(default|conditional)$")

class WorkflowConnectionResponse(BaseModel):
    id: int
    workflow_id: int
    source_component_id: int
    target_component_id: int
    connection_type: str
    created_at: datetime
    
    class Config:
        from_attributes = True

# Workflow Execution Schemas
class WorkflowExecutionRequest(BaseModel):
    query: str = Field(..., min_length=1)
    workflow_id: int
    session_id: Optional[str] = None
    additional_context: Optional[Dict[str, Any]] = None

class WorkflowExecutionResponse(BaseModel):
    success: bool
    response: str
    execution_time: float
    components_executed: List[str]
    metadata: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
