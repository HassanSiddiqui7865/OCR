"""FastAPI application entry point"""
import logging
from pathlib import Path
from fastapi import FastAPI
from src.utils.config import setup_poppler_path
from src.api.routes import router

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configure Poppler path
PROJECT_ROOT = Path(__file__).parent.parent
setup_poppler_path(PROJECT_ROOT)

# Create FastAPI app
app = FastAPI(
    title="PDF OCR API",
    description="FastAPI service for OCR on base64 encoded PDFs using EasyOCR",
    version="1.0.0"
)

# Include routes
app.include_router(router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
