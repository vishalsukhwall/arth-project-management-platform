import logging
from fastapi import FastAPI

from app.core.config import settings

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Policy-Based Access Controlled Project Management Platform",
)


@app.get("/health", tags=["Health"])
def health_check():
    """Health check endpoint."""
    return {"success": True, "message": "Service is healthy", "data": {"status": "ok"}}
