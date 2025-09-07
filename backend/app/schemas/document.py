from pydantic import BaseModel, Field
from pydantic.config import ConfigDict
from typing import Optional, List
from datetime import datetime

class DocumentUpload(BaseModel):
    filename: str
    file_type: str
    file_size: int

class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
    id: int
    filename: str
    original_filename: str
    file_path: str
    file_size: int
    file_type: str
    upload_date: datetime
    processing_status: str
    # Read from ORM attribute `extra_metadata` but expose as `metadata`
    metadata: Optional[str] = Field(default=None, validation_alias='extra_metadata')

class DocumentChunkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
    id: int
    document_id: int
    chunk_index: int
    content: str
    embedding_id: Optional[str] = None
    chunk_size: int
    start_position: int
    end_position: int
    created_at: datetime

class DocumentProcessingStatus(BaseModel):
    document_id: int
    status: str
    progress: float
    message: str
    chunks_processed: int
    total_chunks: int
