"""
Universal Scoring Engine
Multi-client call scoring system with dynamic rubric loading
"""

import logging
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict

logger = logging.getLogger(__name__)


@dataclass

class ScoringResult:
    """Structured scoring output matching frontend expectations"""
    compliance_index: float
    compliance_label: str
    compliance_color: str
    total_score: float
    max_score: float
    category_scores: Dict[str, Any]
    parameter_scores: List[Dict[str, Any]]
    evidence: Dict[str, List[str]]
    client_id: str
    rubric_version: str
    fatal_parameter_failed: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API response"""
        return asdict(self)


class UniversalScoringEngine:
    """
    Multi-client scoring engine supporting all real estate pre-sales calls
    Dynamically loads rubrics based on client_id
    """
    
    def __init__(self, rubric_base_path: str = None):
        """Initialize scoring engine"""
        if rubric_base_path is None:
            self.rubric_base_path = Path(__file__).parent.parent.parent / "api" / "rubrics"
        else:
            self.rubric_base_path = Path(rubric_base_path)
        
        self.rubric_cache = {}
        logger.info(f"Initialized UniversalScoringEngine with base path: {self.rubric_base_path}")
    
    def load_rubric(self, client_id: str) -> Dict:
        """
        Load client rubric with caching and fallback
        
        Args:
            client_id: Client identifier (e.g., 'empire', 'prestige')
            
        Returns:
            Loaded rubric dictionary
        """
        # Check cache first
        if client_id in self.rubric_cache:
            logger.info(f"📦 Using cached rubric for: {client_id}")
            return self.rubric_cache[client_id]
        
        # Try to find rubric file
        search_paths = [
            self.rubric_base_path / "clients" / f"{client_id}_rubric_v2.yaml",
            self.rubric_base_path / "clients" / f"{client_id}_rubric.yaml",
            # Fallback to old location for backward compatibility
            self.rubric_base_path.parent / f"{client_id}_rubric_v2.yaml",
            self.rubric_base_path.parent / f"{client_id}_rubric.yaml",
        ]
        
        import yaml
        
        for rubric_path in search_paths:
            if rubric_path.exists():
                logger.info(f"📄 Loading rubric from: {rubric_path}")
                try:
                    with open(rubric_path, 'r', encoding='utf-8') as f:
                        rubric = yaml.safe_load(f)
                        
                        if rubric is None:
                            logger.warning(f"Empty rubric file: {rubric_path}")
                            continue
                        
                        # Cache it
                        self.rubric_cache[client_id] = rubric
                        return rubric
                        
                except Exception as e:
                    logger.warning(f"Error loading rubric from {rubric_path}: {e}")
                    continue
        
        # If no rubric found, raise error
        raise FileNotFoundError(
            f"No rubric found for client '{client_id}'. "
            f"Searched: {', '.join(str(p) for p in search_paths)}"
        )
    
    def get_rubric_metadata(self, client_id: str) -> Dict[str, Any]:
        """Get rubric metadata without loading full rubric"""
        rubric = self.load_rubric(client_id)
        return rubric.get('metadata', {
            'name': 'Unknown',
            'client_id': client_id,
            'version': 'unknown'
        })
    
    def calculate_compliance_index(
        self,
        total_score: float,
        max_score: float,
        rubric: Dict[str, Any]
    ) -> Dict[str, str]:
        """
        Calculate compliance index and get threshold information
        
        Returns:
            Dict with 'index', 'label', 'color'
        """
        if max_score <= 0:
            compliance = 0.0
        else:
            compliance = (total_score / max_score) * 100
        
        # Get thresholds from rubric or use defaults
        thresholds = rubric.get('compliance_thresholds', {
            'excellent': {'min': 90, 'max': 100, 'label': 'Excellent', 'color': '#10b981'},
            'good': {'min': 75, 'max': 89, 'label': 'Good', 'color': '#3b82f6'},
            'acceptable': {'min': 60, 'max': 74, 'label': 'Acceptable', 'color': '#f59e0b'},
            'needs_improvement': {'min': 40, 'max': 59, 'label': 'Needs Improvement', 'color': '#ef4444'},
            'critical': {'min': 0, 'max': 39, 'label': 'Critical', 'color': '#dc2626'}
        })
        
        # Find matching threshold
        for level, threshold in thresholds.items():
            min_val = threshold.get('min', 0)
            max_val = threshold.get('max', 100)
            if min_val <= compliance <= max_val:
                return {
                    'index': round(compliance, 2),
                    'label': threshold.get('label', level.replace('_', ' ').title()),
                    'color': threshold.get('color', '#gray')
                }
        
        # Default fallback
        return {
            'index': round(compliance, 2),
            'label': 'Unknown',
            'color': '#gray'
        }
    
    def extract_evidence_from_llm_response(
        self,
        llm_response: str,
        parameter_scores: List[Dict[str, Any]]
    ) -> Dict[str, List[str]]:
        """
        Extract evidence from LLM response and parameter scores
        
        Returns:
            Dictionary mapping parameter_id to list of evidence strings
        """
        evidence_dict = {}
        
        for param in parameter_scores:
            param_id = param.get('id', '')
            evidence = param.get('evidence', [])
            rationale = param.get('rationale', '')
            
            evidence_list = []
            
            # Add rationale as first evidence
            if rationale:
                evidence_list.append(rationale)
            
            # Add additional evidence items
            if isinstance(evidence, list):
                evidence_list.extend([str(e) for e in evidence])
            elif isinstance(evidence, str) and evidence:
                evidence_list.append(evidence)
            
            if evidence_list:
                evidence_dict[param_id] = evidence_list
        
        return evidence_dict
    
    def check_fatal_parameters(
        self,
        parameter_scores: List[Dict[str, Any]],
        rubric: Dict[str, Any]
    ) -> bool:
        """
        Check if any fatal parameters scored 0
        
        Returns:
            True if a fatal parameter failed, False otherwise
        """
        # Get list of fatal parameter IDs from rubric
        fatal_params = set()
        for category in rubric.get('categories', []):
            for param in category.get('sub_parameters', []):
                if param.get('is_fatal', False) or param.get('fatal', False):
                    fatal_params.add(param.get('id', ''))
        
        # Check if any fatal parameter scored 0
        for param in parameter_scores:
            param_id = param.get('id', '')
            score = param.get('score', 0)
            
            if param_id in fatal_params and score == 0:
                logger.warning(f"Fatal parameter '{param_id}' scored 0 - setting total to 0")
                return True
        
        return False


def get_scoring_engine() -> UniversalScoringEngine:
    """Get singleton instance of scoring engine"""
    if not hasattr(get_scoring_engine, '_instance'):
        get_scoring_engine._instance = UniversalScoringEngine()
    return get_scoring_engine._instance
