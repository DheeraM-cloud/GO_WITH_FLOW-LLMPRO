from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class ChatMessageCreate(BaseModel):
    content: str = Field(..., min_length=1)
    message_type: str = Field(..., pattern="^(user|system|assistant)$")

class ChatMessageResponse(BaseModel):
    id: int
    session_id: int
    message_type: str
    content: str
    timestamp: datetime
    metadata: Optional[dict] = None
    
    class Config:
        from_attributes = True

class ChatSessionCreate(BaseModel):
    workflow_id: Optional[int] = None
    user_id: Optional[str] = None
    metadata: Optional[dict] = None

class ChatSessionResponse(BaseModel):
    id: int
    session_id: str
    workflow_id: Optional[int]
    user_id: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]
    metadata: Optional[dict] = None
    messages: List[ChatMessageResponse] = []
    
    @classmethod
    def from_orm(cls, obj):
        """Custom from_orm method to map extra_metadata to metadata"""
        data = {
            'id': obj.id,
            'session_id': obj.session_id,
            'workflow_id': obj.workflow_id,
            'user_id': obj.user_id,
            'created_at': obj.created_at,
            'updated_at': obj.updated_at,
            'metadata': obj.extra_metadata if obj.extra_metadata else None,
            'messages': []
        }
        return cls.model_validate(data)
    
    class Config:
        from_attributes = True
