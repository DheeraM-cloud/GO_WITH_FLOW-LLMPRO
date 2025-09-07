#!/usr/bin/env python3
"""
FlowCode Backend Startup Script
"""

import uvicorn
from app.core.config import settings

if __name__ == "__main__":
    print(f"🚀 Starting FlowCode Backend Server...")
    print(f"📡 Server: {settings.HOST}:{settings.PORT}")
    print(f"🔧 Debug Mode: {settings.DEBUG}")
    print(f"📚 API Docs: http://{settings.HOST}:{settings.PORT}/docs")
    print(f"🔍 Health Check: http://{settings.HOST}:{settings.PORT}/health")
    print("=" * 50)
    
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )
