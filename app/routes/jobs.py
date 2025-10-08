from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import List, Dict, Any
import uuid
from datetime import datetime
import os
import shutil
from pathlib import Path
import logging
from app.schemas.job import JobCreate, JobResponse, JobStatusResponse, JobStatus
from app.services.fal_service import fal_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/jobs", tags=["jobs"])

# In-memory job storage
jobs_store: Dict[str, Dict[str, Any]] = {}

# Store fal.ai handlers
fal_handlers: Dict[str, Any] = {}

# Create uploads directory if it doesn't exist
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


@router.post("", response_model=JobResponse, status_code=201)
async def create_job(
    image: UploadFile = File(...),
    prompt: str = Form(...)
):
    """
    Create a new image editing job with fal.ai
    
    - **image**: Image file to process
    - **prompt**: Text prompt for editing
    """
    # Validate image file
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")
    
    # Generate unique job_id
    job_id = str(uuid.uuid4())
    
    # Save uploaded image
    file_extension = os.path.splitext(image.filename)[1]
    saved_filename = f"{job_id}{file_extension}"
    file_path = UPLOAD_DIR / saved_filename
    
    try:
        # Save image to disk
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(image.file, buffer)
        
        # Get the image URL (you may need to adjust this based on your setup)
        image_url = f"/uploads/{saved_filename}"
        
        # Submit job to fal.ai
        fal_result, fal_handler = await fal_service.submit_image_edit(
            image_url=str(file_path),  # Use local file path
            prompt=prompt
        )
        
        # Store job in memory
        job_data = {
            "job_id": job_id,
            "status": JobStatus.PENDING,
            "prompt": prompt,
            "image_url": image_url,
            "result_url": None,
            "created_at": datetime.utcnow().isoformat(),
            "fal_request_id": fal_result.get("request_id"),
            "original_filename": image.filename
        }
        
        jobs_store[job_id] = job_data
        
        # Store the fal handler for status checking
        fal_handlers[job_id] = fal_handler
        
        return JobResponse(**job_data)
        
    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        # Clean up uploaded file on any error
        if file_path.exists():
            file_path.unlink()
        
        import traceback
        error_detail = f"Failed to process job: {str(e)}\n{traceback.format_exc()}"
        logger.error(error_detail)
        
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process job: {str(e)}"
        )


@router.get("/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """
    Get the status of a specific job from fal.ai
    
    - **job_id**: The ID of the job to check
    """
    # Check if job exists in our store
    if job_id not in jobs_store:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = jobs_store[job_id]
    fal_request_id = job.get("fal_request_id")
    
    if not fal_request_id:
        raise HTTPException(status_code=500, detail="Invalid job data")
    
    try:
        # Get the fal handler
        fal_handler = fal_handlers.get(job_id)
        
        if not fal_handler:
            # Handler not found, assume completed or failed
            return JobStatusResponse(
                job_id=job_id,
                status=JobStatus.FAILED,
                progress=0,
                message="Job handler not found"
            )
        
        # Poll fal.ai for status using the handler
        fal_status = await fal_service.get_job_status_with_handler(fal_handler)
        
        # Map fal.ai status to our status
        status_mapping = {
            "IN_QUEUE": JobStatus.PENDING,
            "IN_PROGRESS": JobStatus.PROCESSING,
            "COMPLETED": JobStatus.COMPLETED,
            "FAILED": JobStatus.FAILED
        }
        
        current_status = status_mapping.get(
            fal_status.get("status", "").upper(), 
            JobStatus.PENDING
        )
        
        # Update job status in store
        job["status"] = current_status
        
        # If completed or failed, clean up the handler
        if current_status in [JobStatus.COMPLETED, JobStatus.FAILED]:
            if job_id in fal_handlers:
                del fal_handlers[job_id]
        
        # If completed, get the result
        if current_status == JobStatus.COMPLETED and fal_status.get("result"):
            result = fal_status["result"]
            
            # Extract image URL from fal.ai result
            # fal.ai can return different formats
            result_url = None
            if isinstance(result, dict):
                # Try different possible result formats
                if "images" in result and isinstance(result["images"], list) and len(result["images"]) > 0:
                    result_url = result["images"][0].get("url")
                elif "image" in result:
                    if isinstance(result["image"], dict):
                        result_url = result["image"].get("url")
                    elif isinstance(result["image"], str):
                        result_url = result["image"]
                elif "url" in result:
                    result_url = result["url"]
            
            if result_url:
                job["result_url"] = result_url
        
        # Calculate progress
        progress = 0
        if current_status == JobStatus.PENDING:
            progress = 10
        elif current_status == JobStatus.PROCESSING:
            progress = 50
        elif current_status == JobStatus.COMPLETED:
            progress = 100
        elif current_status == JobStatus.FAILED:
            progress = 0
        
        return JobStatusResponse(
            job_id=job_id,
            status=current_status,
            progress=progress,
            message=f"Job is {current_status.value}"
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get job status: {str(e)}"
        )


@router.get("", response_model=List[JobResponse])
async def get_all_jobs():
    """
    Get all jobs from in-memory store
    """
    # Return all jobs from the in-memory store
    return [JobResponse(**job) for job in jobs_store.values()]
