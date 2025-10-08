from pydantic import BaseModel
from typing import Optional
from enum import Enum


class JobStatus(str, Enum):
    """Job status enumeration"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobCreate(BaseModel):
    """Schema for creating a new job"""
    prompt: str


class JobResponse(BaseModel):
    """Schema for job response"""
    job_id: str
    status: JobStatus
    prompt: str
    image_url: Optional[str] = None
    result_url: Optional[str] = None
    created_at: Optional[str] = None


class JobStatusResponse(BaseModel):
    """Schema for job status response"""
    job_id: str
    status: JobStatus
    progress: Optional[int] = None
    message: Optional[str] = None

