from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
import os
import shutil
from app.core.database import get_db
from app.core.config import settings
from app.services.document_service import DocumentService
from app.schemas.document import DocumentResponse, DocumentChunkResponse, DocumentProcessingStatus
from app.core.database import get_db
from sqlalchemy.orm import Session

router = APIRouter()
document_service = DocumentService()

@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload and process a document"""
    try:
        # Validate file type
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PDF files are supported"
            )
        
        # Validate file size
        if file.size > settings.MAX_FILE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File size exceeds maximum allowed size of {settings.MAX_FILE_SIZE} bytes"
            )
        
        # Create unique filename
        import uuid
        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)
        
        # Save file to disk
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Process the document
        document = document_service.process_uploaded_file(
            file_path=file_path,
            original_filename=file.filename,
            file_size=file.size,
            db=db
        )
        
        return document
        
    except HTTPException:
        raise
    except Exception as e:
        # Clean up file if processing failed
        if 'file_path' in locals() and os.path.exists(file_path):
            os.remove(file_path)
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload document: {str(e)}"
        )

@router.get("/", response_model=List[DocumentResponse])
async def list_documents(db: Session = Depends(get_db)):
    """List all uploaded documents"""
    try:
        from app.models.document import Document
        documents = db.query(Document).order_by(Document.upload_date.desc()).all()
        # Ensure response includes `metadata` field from `extra_metadata`
        return documents
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list documents: {str(e)}"
        )

@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(document_id: int, db: Session = Depends(get_db)):
    """Get a document by ID"""
    try:
        from app.models.document import Document
        document = db.query(Document).filter_by(id=document_id).first()
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document {document_id} not found"
            )
        return document
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get document: {str(e)}"
        )

@router.get("/{document_id}/chunks", response_model=List[DocumentChunkResponse])
async def get_document_chunks(document_id: int, db: Session = Depends(get_db)):
    """Get all chunks for a document"""
    try:
        chunks = document_service.get_document_chunks(document_id, db)
        return chunks
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get document chunks: {str(e)}"
        )

@router.get("/{document_id}/info")
async def get_document_info(document_id: int, db: Session = Depends(get_db)):
    """Get detailed information about a document"""
    try:
        info = document_service.get_document_info(document_id, db)
        return info
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get document info: {str(e)}"
        )

@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(document_id: int, db: Session = Depends(get_db)):
    """Delete a document and all its chunks"""
    try:
        document_service.delete_document(document_id, db)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete document: {str(e)}"
        )

@router.post("/search")
async def search_documents(
    query: str,
    document_ids: List[int] = None,
    top_k: int = 5,
    db: Session = Depends(get_db)
):
    """Search for relevant document chunks"""
    try:
        results = document_service.search_documents(
            query=query,
            document_ids=document_ids,
            top_k=top_k
        )
        return {
            "query": query,
            "results": results,
            "total_results": len(results)
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to search documents: {str(e)}"
        )

@router.get("/{document_id}/status")
async def get_document_processing_status(document_id: int, db: Session = Depends(get_db)):
    """Get the processing status of a document"""
    try:
        from app.models.document import Document, DocumentChunk
        
        document = db.query(Document).filter_by(id=document_id).first()
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document {document_id} not found"
            )
        
        # Count chunks
        chunk_count = db.query(DocumentChunk).filter_by(document_id=document_id).count()
        
        return DocumentProcessingStatus(
            document_id=document_id,
            status=document.processing_status,
            progress=1.0 if document.processing_status == "completed" else 0.5,
            message=f"Document is {document.processing_status}",
            chunks_processed=chunk_count,
            total_chunks=chunk_count
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get document status: {str(e)}"
        )
