"""
Client Detector
Automatically identifies client type from uploaded materials or context
"""

from typing import Dict, Any, Optional
import re

class ClientDetector:
    """Detects client from materials content or explicit specification"""
    
    # Define client signatures (keywords to look for in materials)
    CLIENT_SIGNATURES = {
        'empire': [
            'empire', 'empire real estate', 'empire group', 'empire properties',
            'adityaram', 'aditya ram'
        ],
        'prestige': [
            'prestige', 'prestige group', 'prestige estates', 'prestige constructions'
        ],
        'brigade': [
            'brigade', 'brigade group', 'brigade enterprises', 'brigade realty'
        ],
        'gsquare': [
            'gsquare', 'g square', 'g-square', 'g square builders'
        ],
        'happinest': [
            'happinest', 'happi nest', 'mahindra happinest', 'mahindra'
        ],
    }
    
    def detect_client(
        self, 
        materials: Optional[Dict[str, Any]] = None,
        explicit_client: Optional[str] = None,
        project_name: Optional[str] = None
    ) -> str:
        """
        Detect client from multiple sources
        
        Args:
            materials: Dictionary containing parsed materials (call_script, ready_reckoner, etc.)
            explicit_client: Explicitly specified client_id (highest priority)
            project_name: Project name from request
            
        Returns:
            client_id string (e.g., 'empire', 'prestige', or 'generic')
        """
        
        # Strategy 1: Explicit client specification (highest priority)
        if explicit_client:
            client_id = explicit_client.lower().strip()
            print(f"Client explicitly specified: {client_id}")
            return client_id
        
        # Strategy 2: Check project name mapping
        if project_name:
            mapped_client = self._map_project_to_client(project_name)
            if mapped_client:
                print(f"Client detected from project name: {mapped_client}")
                return mapped_client
        
        # Strategy 3: Check rubric metadata in materials
        if materials and isinstance(materials, dict):
            if 'rubric' in materials and isinstance(materials['rubric'], dict):
                rubric_client = materials['rubric'].get('metadata', {}).get('client_id')
                if rubric_client and isinstance(rubric_client, str):
                    print(f"🎯 Client detected from rubric metadata: {rubric_client}")
                    return rubric_client.lower()
        
        # Strategy 4: Search in materials content
        if materials:
            search_text = self._extract_searchable_text(materials)
            if search_text:
                detected = self._match_signatures(search_text)
                if detected:
                    print(f"🎯 Client detected from content keywords: {detected}")
                    return detected
        
        # Strategy 5: Default to empire (backward compatibility)
        print("⚠ No specific client detected, defaulting to 'empire'")
        return 'empire'
    
    def _map_project_to_client(self, project_name: str) -> Optional[str]:
        """Map project names to client IDs"""
        project_name = project_name.lower().strip()
        
        # Direct mappings
        mappings = {
            'empire': 'empire',
            'gsquare': 'gsquare',
            'g square': 'gsquare',
            'prestige': 'prestige',
            'brigade': 'brigade',
            'happinest': 'happinest'
        }
        
        return mappings.get(project_name)
    
    def _extract_searchable_text(self, materials: Dict[str, Any]) -> str:
        """Extract all searchable text from materials"""
        text_parts = []
        
        # Extract from various material types
        for key in ['call_script', 'ready_reckoner', 'faq', 'script', 'content']:
            if key in materials:
                if isinstance(materials[key], dict):
                    content = materials[key].get('content', '')
                elif isinstance(materials[key], str):
                    content = materials[key]
                else:
                    content = str(materials[key])
                text_parts.append(content)
        
        # Combine and lowercase
        combined = ' '.join(text_parts).lower()
        return combined
    
    def _match_signatures(self, text: str) -> Optional[str]:
        """Match text against client signatures"""
        text = text.lower()
        
        # Count matches for each client
        match_scores = {}
        
        for client_id, keywords in self.CLIENT_SIGNATURES.items():
            score = 0
            for keyword in keywords:
                # Count occurrences
                count = text.count(keyword.lower())
                score += count
            
            if score > 0:
                match_scores[client_id] = score
        
        # Return client with highest score
        if match_scores:
            best_match = max(match_scores.items(), key=lambda x: x[1])
            if best_match[1] >= 2:  # Minimum 2 mentions to be confident
                return best_match[0]
        
        return None
    
    def add_client_signature(self, client_id: str, keywords: list):
        """Dynamically add a new client signature"""
        self.CLIENT_SIGNATURES[client_id] = keywords
        print(f"✓ Added signature for client: {client_id}")


# Testing
if __name__ == "__main__":
    detector = ClientDetector()
    
    # Test cases
    test_materials = {
        'call_script': {
            'content': 'Welcome to Empire Real Estate. This is Adityaram property...'
        }
    }
    
    result = detector.detect_client(materials=test_materials)
    print(f"Detected: {result}")
