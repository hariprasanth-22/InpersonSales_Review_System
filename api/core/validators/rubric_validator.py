"""
Universal Rubric Validator
Ensures all client rubrics follow the required schema
"""

import yaml
from pathlib import Path
from typing import Tuple, List, Dict

class RubricValidator:
    """Validates rubric YAML files against universal schema"""
    
    def __init__(self):
        self.errors = []
        self.warnings = []
    
    def validate_file(self, rubric_path: str) -> Tuple[bool, List[str], List[str]]:
        """
        Validate a rubric YAML file
        
        Args:
            rubric_path: Path to rubric YAML file
            
        Returns:
            (is_valid, errors, warnings)
        """
        self.errors = []
        self.warnings = []
        
        try:
            # Load YAML
            with open(rubric_path, 'r', encoding='utf-8') as f:
                rubric = yaml.safe_load(f)
            
            if not rubric:
                self.errors.append("Empty rubric file")
                return False, self.errors, self.warnings
            
            # Validate structure
            self._validate_structure(rubric)
            self._validate_metadata(rubric.get('metadata', {}))
            self._validate_categories(rubric.get('categories', []))
            
            is_valid = len(self.errors) == 0
            return is_valid, self.errors, self.warnings
            
        except yaml.YAMLError as e:
            self.errors.append(f"YAML parsing error: {str(e)}")
            return False, self.errors, self.warnings
        except Exception as e:
            self.errors.append(f"Validation error: {str(e)}")
            return False, self.errors, self.warnings
    
    def _validate_structure(self, rubric: Dict):
        """Check required top-level keys"""
        required = ['metadata', 'categories']
        for key in required:
            if key not in rubric:
                self.errors.append(f"Missing required top-level key: '{key}'")
    
    def _validate_metadata(self, metadata: Dict):
        """Validate metadata section"""
        required_fields = ['name', 'client_id', 'version']
        for field in required_fields:
            if field not in metadata:
                self.errors.append(f"metadata.{field} is required")
        
        # Check client_id format
        if 'client_id' in metadata:
            client_id = metadata['client_id']
            if not isinstance(client_id, str):
                self.errors.append(f"client_id must be string, got {type(client_id)}")
            elif not client_id.islower():
                self.warnings.append(f"client_id should be lowercase: '{client_id}'")
            elif ' ' in client_id:
                self.errors.append(f"client_id cannot contain spaces: '{client_id}'")
    
    def _validate_categories(self, categories: List):
        """Validate categories array"""
        if not isinstance(categories, list):
            self.errors.append("'categories' must be an array")
            return
        
        if len(categories) == 0:
            self.errors.append("At least one category is required")
            return
        
        for idx, category in enumerate(categories):
            # Check required fields
            required = ['id', 'name', 'max_score']
            for field in required:
                if field not in category:
                    self.errors.append(f"Category {idx}: missing '{field}'")


# CLI tool for testing
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python rubric_validator.py <rubric.yaml>")
        sys.exit(1)
    
    rubric_file = sys.argv[1]
    
    validator = RubricValidator()
    is_valid, errors, warnings = validator.validate_file(rubric_file)
    
    print(f"\n{'='*60}")
    print(f"Validating: {rubric_file}")
    print(f"{'='*60}\n")
    
    if is_valid:
        print("✅ VALID RUBRIC\n")
    else:
        print("❌ INVALID RUBRIC\n")
        print("Errors:")
        for error in errors:
            print(f"  • {error}")
        print()
    
    if warnings:
        print("Warnings:")
        for warning in warnings:
            print(f"  ⚠ {warning}")
        print()
    
    sys.exit(0 if is_valid else 1)
