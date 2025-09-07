from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.embedding_service import EmbeddingService
from app.services.llm_service import LLMService
from app.services.vector_store_service import VectorStoreService

router = APIRouter()

@router.get("/")
async def health_check():
    """Basic health check"""
    return {"status": "healthy", "service": "FlowCode API"}

@router.get("/detailed")
async def detailed_health_check(db: Session = Depends(get_db)):
    """Detailed health check including service dependencies"""
    health_status = {
        "status": "healthy",
        "service": "FlowCode API",
        "database": "unknown",
        "embedding_service": "unknown",
        "llm_service": "unknown",
        "vector_store": "unknown"
    }
    
    # Check database
    try:
        db.execute("SELECT 1")
        health_status["database"] = "healthy"
    except Exception as e:
        health_status["database"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"
    
    # Check embedding service
    try:
        embedding_service = EmbeddingService()
        if embedding_service.model:
            health_status["embedding_service"] = "healthy"
        else:
            health_status["embedding_service"] = "unhealthy: model not loaded"
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["embedding_service"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"
    
    # Check LLM service
    try:
        llm_service = LLMService()
        if llm_service.health_check():
            health_status["llm_service"] = "healthy"
        else:
            health_status["llm_service"] = "unhealthy: model not ready"
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["llm_service"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"
    
    # Check vector store
    try:
        vector_store = VectorStoreService()
        collections = vector_store.list_collections()
        health_status["vector_store"] = "healthy"
    except Exception as e:
        health_status["vector_store"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"
    
    return health_status
