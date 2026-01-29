"""
Materials Parser - Extract text from uploaded PDF and YAML files.
Automatically processes call scripts, ready reckoners, and rubrics.
"""

import logging
import json
from pathlib import Path
from typing import Dict, Any, Optional
import yaml

logger = logging.getLogger(__name__)


class MaterialsParser:
    """Parse and extract content from uploaded material files."""
    
    @staticmethod
    def extract_pdf_text(pdf_path: Path) -> Dict[str, Any]:
        """
        Extract text content from PDF file.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Dictionary with status and extracted content
        """
        try:
            import PyPDF2
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                text_content = []
                full_text = ""
                
                for page_num, page in enumerate(pdf_reader.pages, 1):
                    text = page.extract_text()
                    text_content.append({
                        "page": page_num,
                        "text": text
                    })
                    full_text += text + "\n\n"
                
                return {
                    "status": "success",
                    "pages": text_content,
                    "total_pages": len(text_content),
                    "full_text": full_text.strip()
                }
        except ImportError:
            try:
                import pdfplumber
                with pdfplumber.open(pdf_path) as pdf:
                    text_content = []
                    full_text = ""
                    
                    for page_num, page in enumerate(pdf.pages, 1):
                        text = page.extract_text() or ""
                        text_content.append({
                            "page": page_num,
                            "text": text
                        })
                        full_text += text + "\n\n"
                    
                    return {
                        "status": "success",
                        "pages": text_content,
                        "total_pages": len(text_content),
                        "full_text": full_text.strip()
                    }
            except ImportError:
                logger.error("Neither PyPDF2 nor pdfplumber is installed")
                return {
                    "status": "error",
                    "message": "PDF parser not available. Install PyPDF2 or pdfplumber"
                }
        except Exception as e:
            logger.error(f"Error extracting PDF: {e}")
            return {
                "status": "error",
                "message": str(e)
            }
    
    @staticmethod
    def parse_rubric_yaml(yaml_path: Path) -> Dict[str, Any]:
        """
        Parse rubric YAML file.
        
        Args:
            yaml_path: Path to YAML file
            
        Returns:
            Dictionary with rubric structure
        """
        try:
            with open(yaml_path, 'r', encoding='utf-8') as f:
                rubric = yaml.safe_load(f)
            
            if not rubric:
                return {
                    "status": "error",
                    "message": "Empty or invalid YAML file"
                }
            
            return {
                "status": "success",
                "rubric": rubric
            }
        except Exception as e:
            logger.error(f"Error parsing YAML: {e}")
            return {
                "status": "error",
                "message": str(e)
            }
    
    @staticmethod
    def process_materials(
        script_path: Optional[Path] = None,
        reckoner_path: Optional[Path] = None,
        rubric_path: Optional[Path] = None
    ) -> Dict[str, Any]:
        """
        Process all uploaded materials and extract content to JSON.
        
        Args:
            script_path: Path to call script PDF
            reckoner_path: Path to ready reckoner PDF
            rubric_path: Path to rubric YAML
            
        Returns:
            Complete materials JSON with all extracted content
        """
        materials_json = {
            "call_script": None,
            "ready_reckoner": None,
            "rubric": None,
            "extraction_successful": False
        }
        
        try:
            # Extract call script
            if script_path and script_path.exists():
                logger.info(f"Extracting call script from: {script_path}")
                script_data = MaterialsParser.extract_pdf_text(script_path)
                if script_data["status"] == "success":
                    materials_json["call_script"] = {
                        "filename": script_path.name,
                        "content": script_data["full_text"],
                        "pages": script_data["total_pages"]
                    }
                    logger.info(f"✓ Call script extracted: {script_data['total_pages']} pages")
            
            # Extract ready reckoner
            if reckoner_path and reckoner_path.exists():
                logger.info(f"Extracting ready reckoner from: {reckoner_path}")
                reckoner_data = MaterialsParser.extract_pdf_text(reckoner_path)
                if reckoner_data["status"] == "success":
                    materials_json["ready_reckoner"] = {
                        "filename": reckoner_path.name,
                        "content": reckoner_data["full_text"],
                        "pages": reckoner_data["total_pages"]
                    }
                    logger.info(f"✓ Ready reckoner extracted: {reckoner_data['total_pages']} pages")
            
            # Parse rubric
            if rubric_path and rubric_path.exists():
                logger.info(f"Parsing rubric from: {rubric_path}")
                rubric_data = MaterialsParser.parse_rubric_yaml(rubric_path)
                if rubric_data["status"] == "success":
                    materials_json["rubric"] = rubric_data["rubric"]
                    logger.info("✓ Rubric parsed successfully")
            
            # Mark as successful if at least one material was extracted
            materials_json["extraction_successful"] = any([
                materials_json["call_script"] is not None,
                materials_json["ready_reckoner"] is not None,
                materials_json["rubric"] is not None
            ])
            
            logger.info(f"Materials extraction complete. Success: {materials_json['extraction_successful']}")
            return materials_json
            
        except Exception as e:
            logger.error(f"Error processing materials: {e}")
            return {
                "call_script": None,
                "ready_reckoner": None,
                "rubric": None,
                "extraction_successful": False,
                "error": str(e)
            }
