from fastapi import APIRouter
from datetime import datetime
import psutil
import os

router = APIRouter(tags=["system"])

@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "Food Chatbot AI",
        "version": "2.0.0",
        "system": {
            "cpu_percent": psutil.cpu_percent(),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_usage": psutil.disk_usage("/").percent,
            "process_id": os.getpid()
        }
    }

@router.get("/ping")
async def ping():
    return {"message": "pong", "timestamp": datetime.now().isoformat()}
