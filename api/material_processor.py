"""
Material processor for loading and structuring uploaded audit materials.
Converts raw files (PDF, DOCX, TXT, XLSX, YAML) into AI-ready JSON format.
"""

import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
import yaml
import json

logger = logging.getLogger(__name__)


def load_call_script(file_path: Path) -> Dict[str, Any]:
    """
    Load call script from PDF, DOCX, or TXT file and extract major call flow steps.

    Args:
        file_path: Path to the call script file

    Returns:
        Dictionary with "steps" key containing list of major call flow steps

    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If file format is unsupported or processing fails
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Call script file not found: {file_path}")

    file_extension = file_path.suffix.lower()

    try:
        if file_extension == '.txt':
            # Read plain text file
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            # Split into major sections based on common patterns
            sections = _extract_call_script_sections(content)
            return sections

        elif file_extension == '.pdf':
            # Extract text from PDF
            text_content = _extract_pdf_text(file_path)
            sections = _extract_call_script_sections(text_content)
            return sections

        elif file_extension in ['.docx', '.doc']:
            # Extract text from Word document
            text_content = _extract_docx_text(file_path)
            sections = _extract_call_script_sections(text_content)
            return sections

        else:
            raise ValueError(f"Unsupported file format for call script: {file_extension}")

    except Exception as e:
        logger.error(f"Error loading call script from {file_path}: {str(e)}")
        raise ValueError(f"Failed to load call script: {str(e)}")


def load_reckoner(file_path: Path) -> List[str]:
    """
    Load reckoner data from PDF, XLSX, DOCX file and extract factual rules.

    Args:
        file_path: Path to the reckoner file

    Returns:
        List of factual rules, pricing, eligibility, and process details as strings

    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If file format is unsupported or processing fails
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Reckoner file not found: {file_path}")

    file_extension = file_path.suffix.lower()

    try:
        if file_extension in ['.xlsx', '.xls', '.xlsm']:
            # Extract data from Excel file
            facts = _extract_excel_facts(file_path)
            return facts

        elif file_extension == '.pdf':
            # Extract text from PDF and parse facts
            text_content = _extract_pdf_text(file_path)
            facts = _extract_reckoner_facts_from_text(text_content)
            return facts

        elif file_extension in ['.docx', '.doc']:
            # Extract text from Word document and parse facts
            text_content = _extract_docx_text(file_path)
            facts = _extract_reckoner_facts_from_text(text_content)
            return facts

        else:
            raise ValueError(f"Unsupported file format for reckoner: {file_extension}")

    except Exception as e:
        logger.error(f"Error loading reckoner from {file_path}: {str(e)}")
        raise ValueError(f"Failed to load reckoner: {str(e)}")


def load_rubric(file_path: Path) -> Dict[str, Any]:
    """
    Load rubric from YAML file exactly as-is.

    Args:
        file_path: Path to the rubric YAML file

    Returns:
        Rubric data as dictionary preserving all structure

    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If YAML parsing fails
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Rubric file not found: {file_path}")

    if file_path.suffix.lower() != '.yaml':
        raise ValueError(f"Rubric file must be YAML format: {file_path}")

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            rubric_data = yaml.safe_load(f)

        if rubric_data is None:
            raise ValueError("Rubric file is empty or contains no valid YAML")

        return rubric_data

    except yaml.YAMLError as e:
        logger.error(f"YAML parsing error in {file_path}: {e}")
        raise ValueError(f"Failed to parse rubric YAML file: {e}") from e


def load_project_materials(project: str) -> Dict[str, Any]:
    """
    Load all project materials and return structured dictionary.

    Args:
        project: Project name (e.g., "Empire", "GSquare")

    Returns:
        Dictionary with call_script, reckoner, and rubric data

    Raises:
        ValueError: If any required material is missing
    """
    materials_dir = Path("fuel-docs") / project / "materials"

    if not materials_dir.exists():
        raise ValueError(f"Materials directory not found for project '{project}': {materials_dir}")

    result = {}

    # Load call script
    call_script_files = list(materials_dir.glob("*call*script*")) + list(materials_dir.glob("*calling*script*"))
    if not call_script_files:
        raise ValueError(f"No call script file found in {materials_dir}")

    call_script_path = call_script_files[0]  # Use first matching file
    logger.info(f"Loading call script: {call_script_path}")
    result["call_script"] = load_call_script(call_script_path)

    # Load reckoner
    reckoner_files = list(materials_dir.glob("*reckoner*")) + list(materials_dir.glob("*ready*reckoner*"))
    if not reckoner_files:
        raise ValueError(f"No reckoner file found in {materials_dir}")

    reckoner_path = reckoner_files[0]  # Use first matching file
    logger.info(f"Loading reckoner: {reckoner_path}")
    result["reckoner"] = load_reckoner(reckoner_path)

    # Load rubric
    rubric_files = list(materials_dir.glob("*.yaml"))
    if not rubric_files:
        raise ValueError(f"No rubric YAML file found in {materials_dir}")

    rubric_path = rubric_files[0]  # Use first YAML file
    logger.info(f"Loading rubric: {rubric_path}")
    result["rubric"] = load_rubric(rubric_path)

    logger.info(f"Successfully loaded all materials for project '{project}'")
    return result


# Helper functions for file processing

def _extract_pdf_text(file_path: Path) -> str:
    """Extract text content from PDF file."""
    try:
        # Try PyPDF2 first
        import PyPDF2
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            text_content = []
            for page in pdf_reader.pages:
                text_content.append(page.extract_text())
            return "\n".join(text_content)
    except ImportError:
        try:
            # Fallback to pdfplumber
            import pdfplumber
            with pdfplumber.open(file_path) as pdf:
                text_content = []
                for page in pdf.pages:
                    text_content.append(page.extract_text() or "")
                return "\n".join(text_content)
        except ImportError:
            # Basic fallback - read as binary and try to extract text
            logger.warning(f"PDF processing libraries not available. Attempting basic text extraction for {file_path}")
            with open(file_path, 'rb') as f:
                content = f.read()
            # Try to decode as UTF-8 text (may not work for all PDFs)
            try:
                return content.decode('utf-8', errors='ignore')
            except:
                raise ValueError("PDF processing requires PyPDF2 or pdfplumber. Install with: pip install PyPDF2 pdfplumber")


def _extract_docx_text(file_path: Path) -> str:
    """Extract text content from DOCX file."""
    try:
        import docx
        doc = docx.Document(file_path)
        text_content = []
        for paragraph in doc.paragraphs:
            text_content.append(paragraph.text)
        return "\n".join(text_content)
    except ImportError:
        logger.warning(f"python-docx not available. Attempting basic text extraction for {file_path}")
        # Basic fallback - try to read as text
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except:
            raise ValueError("DOCX processing requires python-docx. Install with: pip install python-docx")


def _extract_excel_facts(file_path: Path) -> List[str]:
    """Extract factual data from Excel file."""
    try:
        import pandas as pd
        excel_file = pd.ExcelFile(file_path, engine='openpyxl')

        facts = []
        for sheet_name in excel_file.sheet_names:
            df = pd.read_excel(file_path, sheet_name=sheet_name, engine='openpyxl')

            # Convert to facts
            for _, row in df.iterrows():
                row_facts = []
                for col, value in row.items():
                    if pd.notna(value):
                        row_facts.append(f"{col}: {value}")
                if row_facts:
                    facts.append(" | ".join(row_facts))

        return facts

    except ImportError:
        logger.warning(f"pandas/openpyxl not available. Cannot process Excel file {file_path}")
        raise ValueError("Excel processing requires pandas and openpyxl. Install with: pip install pandas openpyxl")


def _extract_call_script_sections(text: str) -> List[str]:
    """Extract major call flow sections from text content."""
    # Split by common section markers
    sections = []

    # Look for patterns like **Section**, ## Section, or numbered steps
    lines = text.split('\n')
    current_section = []
    section_title = ""

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Check if this is a section header
        if (line.startswith('**') and line.endswith('**')) or \
           (line.startswith('##') or line.startswith('#')) or \
           (len(line) < 100 and any(keyword in line.lower() for keyword in
            ['executive:', 'customer:', 'step', 'phase', 'section', 'introduction', 'greeting', 'closing'])):

            # Save previous section if it exists
            if current_section:
                section_text = f"{section_title}\n" + "\n".join(current_section) if section_title else "\n".join(current_section)
                sections.append(section_text.strip())

            # Start new section
            section_title = line
            current_section = []
        else:
            current_section.append(line)

    # Add the last section
    if current_section:
        section_text = f"{section_title}\n" + "\n".join(current_section) if section_title else "\n".join(current_section)
        sections.append(section_text.strip())

    # If no sections found, treat the whole text as one section
    if not sections:
        sections = [text.strip()]

    return sections


def _extract_reckoner_facts_from_text(text: str) -> List[str]:
    """Extract factual information from reckoner text content."""
    facts = []

    # Split into lines and look for key-value patterns
    lines = text.split('\n')

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Look for patterns like "Key: Value" or "Key - Value"
        if ':' in line or ' - ' in line:
            facts.append(line)

        # Also include lines that look like factual data
        elif len(line) > 10 and not line.startswith('#') and not line.startswith('//'):
            # Check if it contains numbers, prices, or specific terms
            if any(keyword in line.lower() for keyword in
                   ['price', 'cost', 'rate', 'sqft', 'acres', 'approved', 'dtcp', 'rera', 'loan', 'bank']):
                facts.append(line)

    return facts
