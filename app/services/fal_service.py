import fal_client
from typing import Dict, Any, Optional
import base64
from pathlib import Path
from app.config import settings


class FalAIService:
    """Service for interacting with fal.ai API"""
    
    def __init__(self):
        """Initialize fal.ai client with API key"""
        if not settings.FAL_KEY:
            raise ValueError("FAL_KEY is not configured in environment variables")
        
        # Set up fal client credentials
        import os
        os.environ["FAL_KEY"] = settings.FAL_KEY
    
    def _file_to_data_url(self, file_path: str) -> str:
        """
        Convert a local file to a data URL for fal.ai
        
        Args:
            file_path: Path to the image file
        
        Returns:
            Data URL string
        """
        path = Path(file_path)
        with path.open("rb") as f:
            image_data = base64.b64encode(f.read()).decode()
        
        # Determine mime type from extension
        mime_types = {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".gif": "image/gif",
            ".webp": "image/webp"
        }
        mime_type = mime_types.get(path.suffix.lower(), "image/jpeg")
        
        return f"data:{mime_type};base64,{image_data}"
    
    async def submit_image_edit(
        self, 
        image_url: str, 
        prompt: str,
        model: str = "fal-ai/aura-flow"
    ) -> tuple[Dict[str, Any], Any]:
        """
        Submit an image editing job to fal.ai
        
        Args:
            image_url: URL or path to the input image
            prompt: Text prompt for editing
            model: fal.ai model to use (default: aura-flow)
        
        Returns:
            Dict containing request_id and status
        """
        try:
            # If it's a local file path, convert to data URL
            if Path(image_url).exists():
                image_url = self._file_to_data_url(image_url)
            
            # Submit job to fal.ai
            handler = fal_client.submit(
                model,
                arguments={
                    "prompt": prompt,
                    "image_url": image_url,
                    "sync_mode": False  # Async mode
                }
            )
            
            result_dict = {
                "request_id": handler.request_id,
                "status": "pending"
            }
            
            # Return both the dict and the handler
            return result_dict, handler
        except Exception as e:
            import traceback
            error_msg = f"Failed to submit job to fal.ai: {str(e)}\n{traceback.format_exc()}"
            raise Exception(error_msg)
    
    async def get_job_status_with_handler(self, handler: Any) -> Dict[str, Any]:
        """
        Get the status of a fal.ai job using the handler object
        
        Args:
            handler: The fal.ai handler object from submit
        
        Returns:
            Dict containing status and result (if completed)
        """
        try:
            # Get the handler from request_id
            import asyncio
            loop = asyncio.get_event_loop()
            
            def check_status():
                # Check status NON-BLOCKING - don't call handler.get() as it blocks!
                try:
                    # Check if handler has status method
                    if hasattr(handler, 'status'):
                        status_result = handler.status()
                        status_type = type(status_result).__name__
                        
                        # Check the type name of the status object
                        if status_type == 'Completed' or status_type == 'Succeeded':
                            # Job is done, get the result
                            result = handler.get()
                            return {"completed": True, "result": result}
                        elif status_type in ['Failed', 'Error']:
                            return {"completed": False, "result": None, "failed": True}
                        elif status_type in ['InProgress', 'InQueue', 'Pending']:
                            return {"completed": False, "result": None}
                        else:
                            # Unknown status - check if it's a dict
                            if isinstance(status_result, dict):
                                status_code = status_result.get('status', '').upper()
                                if status_code in ['COMPLETED', 'SUCCEEDED']:
                                    result = handler.get()
                                    return {"completed": True, "result": result}
                            # Default to in progress
                            return {"completed": False, "result": None}
                    else:
                        # No status method - assume still processing
                        return {"completed": False, "result": None}
                        
                except Exception as e:
                    # Job not ready yet or error
                    return {"completed": False, "result": None}
            
            status_info = await loop.run_in_executor(None, check_status)
            
            if status_info["completed"]:
                result = status_info["result"]
                
                return {
                    "request_id": handler.request_id,
                    "status": "COMPLETED",
                    "logs": [],
                    "result": result
                }
            else:
                return {
                    "request_id": handler.request_id,
                    "status": "IN_PROGRESS",
                    "logs": [],
                    "result": None
                }
                
        except Exception as e:
            import traceback
            error_msg = f"Failed to get job status from fal.ai: {str(e)}\n{traceback.format_exc()}"
            
            # If there's an error accessing the job, it might be failed
            error_str = str(e).lower()
            if "not found" in error_str or "does not exist" in error_str:
                return {
                    "request_id": handler.request_id,
                    "status": "FAILED",
                    "logs": [],
                    "result": None
                }
            
            raise Exception(f"Failed to get job status from fal.ai: {str(e)}")
    
    async def get_job_status(self, request_id: str) -> Dict[str, Any]:
        """
        Get the status of a fal.ai job
        
        Args:
            request_id: The request ID from fal.ai
        
        Returns:
            Dict containing status and result (if completed)
        """
        try:
            # Get the handler from request_id
            import asyncio
            loop = asyncio.get_event_loop()
            
            def check_status():
                # Try to check status using the handler
                try:
                    # For now, we'll just return in_progress since we can't easily check
                    # The proper way would be to store the handler object, but that's not serializable
                    # So we return in_progress and let the frontend keep polling
                    return {"completed": False, "result": None}
                except Exception as e:
                    return {"completed": False, "result": None}
            
            status_info = await loop.run_in_executor(None, check_status)
            
            if status_info["completed"]:
                result = status_info["result"]
                
                return {
                    "request_id": request_id,
                    "status": "COMPLETED",
                    "logs": [],
                    "result": result
                }
            else:
                return {
                    "request_id": request_id,
                    "status": "IN_PROGRESS",
                    "logs": [],
                    "result": None
                }
                
        except Exception as e:
            import traceback
            error_msg = f"Failed to get job status from fal.ai: {str(e)}\n{traceback.format_exc()}"
            
            # If there's an error accessing the job, it might be failed
            error_str = str(e).lower()
            if "not found" in error_str or "does not exist" in error_str:
                return {
                    "request_id": request_id,
                    "status": "FAILED",
                    "logs": [],
                    "result": None
                }
            
            raise Exception(f"Failed to get job status from fal.ai: {str(e)}")
    
    async def get_job_result(self, request_id: str) -> Optional[Dict[str, Any]]:
        """
        Get the final result of a completed fal.ai job
        
        Args:
            request_id: The request ID from fal.ai
        
        Returns:
            Dict containing the result data or None if not ready
        """
        try:
            import asyncio
            loop = asyncio.get_event_loop()
            
            def get_result():
                handler = fal_client.get(request_id)
                return handler.get()
            
            result = await loop.run_in_executor(None, get_result)
            
            return result
            
        except Exception as e:
            import traceback
            error_msg = f"Failed to get job result from fal.ai: {str(e)}\n{traceback.format_exc()}"
            raise Exception(f"Failed to get job result from fal.ai: {str(e)}")


# Singleton instance
fal_service = FalAIService()

