"""
Material upload endpoints.
"""

import logging
import subprocess
import sys
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

router = APIRouter()


async def run_extraction(project: str):
    """Run extraction script for the project."""
    try:
        project_lower = project.lower()
        script_name = f"extract_{project_lower}_files.py"
        script_path = Path(__file__).parent.parent / script_name
        
        if not script_path.exists():
            logger.warning(f"Extraction script not found: {script_path}")
            return {"status": "skipped", "message": f"No extraction script for project {project}"}
        
        logger.info(f"Running extraction script: {script_path}")
        
        # Run extraction in background
        result = subprocess.run(
            [sys.executable, str(script_path)],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0:
            logger.info(f"Extraction successful for {project}")
            return {"status": "success", "output": result.stdout}
        else:
            logger.error(f"Extraction failed: {result.stderr}")
            return {"status": "error", "message": result.stderr}
            
    except Exception as e:
        logger.error(f"Error running extraction: {str(e)}")
        return {"status": "error", "message": str(e)}


@router.post("/upload-materials")
async def upload_materials(
    project: str = Form(...),
    material_type: str = Form(...),
    file: UploadFile = File(...)
):
    """
    Upload material files for a project and automatically extract them.

    Accepts:
    - project: Project name (e.g., "Empire")
    - material_type: Type of material (call_script, reckoner, rubric)
    - file: The file to upload
    """
    logger.info(f"Received upload request for project: {project}, material_type: {material_type}, filename: {file.filename}")

    # Validate material_type
    allowed_types = ["call_script", "reckoner", "rubric"]
    if material_type not in allowed_types:
        raise HTTPException(status_code=400, detail=f"Invalid material_type. Must be one of: {', '.join(allowed_types)}")

    # Create directory structure - save to both materials subdirectory AND main project directory
    project_dir = Path("fuel-docs") / project
    materials_dir = project_dir / "materials"
    materials_dir.mkdir(parents=True, exist_ok=True)

    # Save file to materials subdirectory
    materials_file_path = materials_dir / file.filename
    
    # Also save to main project directory for extraction script compatibility
    main_file_path = project_dir / file.filename
    
    try:
        content = await file.read()
        
        # Save to materials directory
        with open(materials_file_path, "wb") as f:
            f.write(content)
        logger.info(f"File saved to materials dir: {materials_file_path}")
        
        # Save to main project directory
        with open(main_file_path, "wb") as f:
            f.write(content)
        logger.info(f"File saved to main dir: {main_file_path}")
        
    except Exception as e:
        logger.error(f"Error saving file: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error saving file: {str(e)}")

    # Run extraction after upload
    extraction_result = await run_extraction(project)
    
    # Return response
    return JSONResponse(content={
        "status": "uploaded",
        "project": project,
        "material_type": material_type,
        "filename": file.filename,
        "extraction": extraction_result
    })
