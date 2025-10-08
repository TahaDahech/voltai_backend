from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from app.config import settings
from app.routes import jobs
import time
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Voltai API",
    description="Backend API for Voltai project",
    version="0.1.0",
)

# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.info("="*60)
    logger.info(f"📥 {request.method} {request.url.path}")
    logger.info("="*60)
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time
    logger.info(f"📤 Response: {response.status_code} (took {duration:.2f}s)")
    return response

# CORS middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    logger.info("="*60)
    logger.info("HEALTH CHECK ENDPOINT HIT!")
    logger.info("="*60)
    return {"status": "healthy", "message": "Server is running!"}

@app.get("/test")
async def test_endpoint():
    """Test endpoint with lots of logging"""
    logger.info("="*60)
    logger.info("🧪 TEST ENDPOINT WAS HIT!!!")
    logger.info("="*60)
    return {"message": "If you see this, the server is working!", "test": "success"}


# Include routers
app.include_router(jobs.router)

# Create uploads directory if it doesn't exist
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# Mount static files AFTER routes to avoid conflicts
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

