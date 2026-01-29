"""
FastAPI application main file.
"""

import logging
from pathlib import Path
from typing import Dict, Any

from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError

from .schemas import (
    TranscriptionResponse,
    ScoringResponse,
    ReportResponse
)
from .transcription import transcribe_audio
from .scoring import score_transcript
from .reporting import generate_report
from .uploads import router as uploads_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Audio Transcription and Review API")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(uploads_router)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle request validation errors with better logging."""
    logger.error(f"Request validation error: {exc.errors()}")
    logger.error(f"Request headers: {dict(request.headers)}")
    logger.error(f"Request content type: {request.headers.get('content-type', 'Not set')}")
    return JSONResponse(
        status_code=400,
        content={"detail": str(exc), "errors": exc.errors()}
    )


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Audio Transcription and Review API",
        "version": "1.0.0",
        "endpoints": {
            "transcribe": "/transcribe-audio",
            "score": "/score-transcript",
            "report": "/generate-report"
        }
    }


@app.get("/debug-materials/{project}")
async def debug_materials(project: str = "Empire"):
    """Debug endpoint to check if materials are loaded for a project."""
    try:
        from pathlib import Path
        import json
        
        base_path = Path("fuel-docs")
        project_path = base_path / project
        
        result = {
            "project": project,
            "fuel_docs_exists": base_path.exists(),
            "project_dir_exists": project_path.exists(),
            "files_in_project_dir": [],
            "materials_dir_exists": False,
            "files_in_materials_dir": [],
            "extracted_json_exists": False,
            "extracted_json_keys": []
        }
        
        if project_path.exists():
            result["files_in_project_dir"] = [f.name for f in project_path.iterdir() if f.is_file()]
            
            materials_path = project_path / "materials"
            if materials_path.exists():
                result["materials_dir_exists"] = True
                result["files_in_materials_dir"] = [f.name for f in materials_path.iterdir() if f.is_file()]
            
            json_file = project_path / f"{project.lower()}_extracted_data.json"
            if json_file.exists():
                result["extracted_json_exists"] = True
                with open(json_file, 'r') as f:
                    data = json.load(f)
                    result["extracted_json_keys"] = list(data.get("files", {}).keys())
        
        return JSONResponse(content=result)
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)



@app.post("/transcribe-audio")
async def transcribe_audio_endpoint(
    request: Request,
    file: UploadFile = File(...)
):
    """
    Transcribe audio file endpoint.
    
    Accepts an audio file and returns transcription with speaker-wise segments and timing.
    """
    # Log request details for debugging
    logger.info(f"Request method: {request.method}")
    logger.info(f"Request content-type: {request.headers.get('content-type', 'Not set')}")
    
    # Handle case where filename might be None
    import uuid
    filename = file.filename or f"audio_{uuid.uuid4().hex[:8]}"
    logger.info(f"Received transcription request for file: {filename}")
    logger.info(f"File content type: {file.content_type}")
    logger.info(f"File size: {file.size if hasattr(file, 'size') else 'Unknown'}")
    
    # Validate file was received
    if file is None:
        logger.error("No file received in request")
        raise HTTPException(status_code=400, detail="No file provided in request")
    
    # Create temporary directory for uploaded files
    tmp_dir = Path(".tmp_audio")
    tmp_dir.mkdir(parents=True, exist_ok=True)
    
    # Save uploaded file temporarily - ensure safe filename
    audio_path = tmp_dir / filename
    
    try:
        # Read file content first
        content = await file.read()
        if not content:
            logger.error("Uploaded file is empty")
            raise HTTPException(status_code=400, detail="Uploaded file is empty")
        
        logger.info(f"Received file content: {len(content)} bytes")
        
        # Save uploaded file
        with open(audio_path, "wb") as f:
            f.write(content)
        
        logger.info(f"Saved uploaded file to: {audio_path} (size: {len(content)} bytes)")
        
        # Transcribe audio
        transcription_result = await transcribe_audio(audio_path)
        
        logger.info(f"Transcription completed for {filename}")
        logger.info(f"Found {len(transcription_result.get('speaker_segments', []))} speaker segments")
        
        # Return transcription response
        return JSONResponse(content=transcription_result)
        
    except ValueError as e:
        logger.error(f"Transcription error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing audio file {file.filename}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error processing audio file: {str(e)}"
        )
    finally:
        # Clean up temporary file
        try:
            if audio_path.exists():
                audio_path.unlink()
                logger.info(f"Cleaned up temporary file: {audio_path}")
        except Exception as e:
            logger.warning(f"Could not clean up temporary file: {e}")


@app.post("/score-transcript")
async def score_transcript_endpoint(transcript_data: Dict[str, Any]):
    """
    Score transcript endpoint using OpenAI with auto-generated prompts from uploaded materials.

    Supports both V1 (binary yes/no/na) and V2 (granular 0-max scoring with auto-prompts).

    Expected input:
    {
        "transcription": "Full transcript text...",
        "speaker_segments": [...] (optional),
        "audio_insights": {...} (optional),
        "project": "Empire" or "GSquare" (optional, defaults to "Empire"),
        "version": "v1" or "v2" (optional, defaults to "v2")
    }
    
    Returns ScoringResponse with:
    - compliance_index: Overall score (0-100)
    - metrics: Array of individual metric scores
    - metric_distribution: Count of Good/Neutral/Bad metrics
    - logic_trace: Explainability trace
    """
    version = transcript_data.get("version", "v2").lower()
    project = transcript_data.get("project", "Empire")
    logger.info(f"Received score transcript request (version: {version}, project: {project})")

    try:
        if version == "v2":
            # Use V2 scoring system with auto-generated prompts
            from .scoring_v2 import score_transcript_main
            score_result = score_transcript_main(transcript_data)
        else:
            # Use V1 scoring system (legacy)
            score_result = score_transcript(transcript_data)

        return JSONResponse(content=score_result)
    except ValueError as e:
        error_msg = str(e)
        logger.error(f"Validation error: {error_msg}")
        
        # Print full traceback for debugging
        import traceback
        logger.error(f"Full traceback:\n{traceback.format_exc()}")

        # Check if this is a materials validation error
        if "Audit materials not uploaded" in error_msg:
            raise HTTPException(status_code=400, detail=error_msg)
        else:
            raise HTTPException(status_code=400, detail=error_msg)
    except Exception as e:
        logger.error(f"Error scoring transcript: {str(e)}")
        
        # Print full traceback for debugging
        import traceback
        tb = traceback.format_exc()
        logger.error(f"Full traceback:\n{tb}")
        
        # Write to file for debugging
        with open("last_server_error.log", "w") as f:
            f.write(f"Error: {str(e)}\n\nTraceback:\n{tb}")
        
        raise HTTPException(
            status_code=500,
            detail=f"Error scoring transcript: {str(e)}"
        )


@app.post("/generate-report")
async def generate_report_endpoint(request_data: Dict[str, Any]):
    """
    Generate report endpoint.
    
    Accepts a request with transcript_data and score_data and returns a structured report.
    
    Expected input:
    {
        "transcript_data": {"transcription": "...", "speaker_segments": [...]},
        "score_data": {...}
    }
    
    Returns ReportResponse with:
    - summaries: Overall, agent, and client summaries
    - transcript_available: Boolean indicating if transcript is available
    - score_available: Boolean indicating if score is available
    """
    logger.info("Received generate report request")
    
    try:
        transcript_data = request_data.get("transcript_data", {})
        score_data = request_data.get("score_data", {})
        
        if not transcript_data:
            raise ValueError("transcript_data is required")
        if not score_data:
            raise ValueError("score_data is required")
        
        # Generate internal report
        report_result = generate_report(transcript_data, score_data)
        
        # Transform to frontend format
        from .reporting import transform_to_frontend_format
        transformed_report = transform_to_frontend_format(report_result, score_data)
        
        return JSONResponse(content=transformed_report)
    except Exception as e:
        logger.error(f"Error generating report: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error generating report: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
