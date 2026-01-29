"""
Universal Report Generator - Auto-generates comprehensive call analysis reports.
Creates Overall Summary, Agent Scorecard, and Client Outcome sections.
"""

import logging
from typing import Dict, Any, List
from openai import OpenAI
from ..config import OPENAI_API_KEY, OPENAI_MODEL, AZURE_ENDPOINT

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Generate comprehensive reports from scoring data."""
    
    def __init__(self):
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required for report generation")
        
        self.client = OpenAI(
            api_key=OPENAI_API_KEY,
            base_url=AZURE_ENDPOINT
        )
    
    def generate_complete_report(
        self,
        transcript: str,
        scores_json: Dict[str, Any],
        neural_markers: List[Dict[str, Any]],
        logic_trace: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate complete report with all three sections.
        
        Args:
            transcript: Full call transcript
            scores_json: Scoring results
            neural_markers: Detailed parameter scores
            logic_trace: Decision logic for each criterion
            
        Returns:
            Complete report with overall_summary, agent_scorecard, client_outcome
        """
        try:
            prompt = self._build_report_prompt(
                transcript, scores_json, neural_markers, logic_trace
            )
            
            response = self.client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert call quality analyst generating executive reports."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                response_format={"type": "json_object"}
            )
            
            import json
            report_data = json.loads(response.choices[0].message.content)
            
            # Ensure all required sections exist
            report = {
                "overall_summary": report_data.get("overall_summary", "Report generation incomplete."),
                "agent_scorecard": self._format_agent_scorecard(
                    report_data.get("agent_scorecard", {}),
                    neural_markers
                ),
                "client_outcome": report_data.get("client_outcome", {
                    "conversion_prediction": "Unknown",
                    "next_steps": [],
                    "risks": [],
                    "evidence": []
                })
            }
            
            logger.info("✓ Report generation successful")
            return report
            
        except Exception as e:
            logger.error(f"Error generating report: {e}")
            return self._generate_fallback_report(scores_json, neural_markers)
    
    def _build_report_prompt(
        self,
        transcript: str,
        scores_json: Dict[str, Any],
        neural_markers: List[Dict[str, Any]],
        logic_trace: List[Dict[str, Any]]
    ) -> str:
        """Build comprehensive prompt for report generation."""
        
        compliance_index = scores_json.get("compliance_index", 0)
        compliance_label = scores_json.get("compliance_label", "Unknown")
        
        # Summarize neural markers by category
        category_summary = {}
        for marker in neural_markers:
            category = marker.get("category", "General")
            if category not in category_summary:
                category_summary[category] = []
            category_summary[category].append({
                "parameter": marker.get("parameter"),
                "score": marker.get("score"),
                "max_score": marker.get("max_score")
            })
        
        prompt = f"""Generate a comprehensive call analysis report based on the following data:

COMPLIANCE INDEX: {compliance_index}/100 ({compliance_label})

TRANSCRIPT:
{transcript[:3000]}...

CATEGORY PERFORMANCE:
{self._format_category_summary(category_summary)}

DETAILED SCORES:
{self._format_neural_markers_summary(neural_markers[:10])}

TASK:
Generate a JSON report with three sections:

1. overall_summary (string): 
   - 3-5 paragraph executive summary
   - Cover: call purpose, flow, agent performance, compliance level, key strengths, areas for improvement, final recommendation
   
2. agent_scorecard (object):
   - category_scores: array of {{category, score, max_score, badge}}
   - strengths: array of specific positive behaviors with evidence
   - improvements: array of specific areas needing work with actionable advice
   
3. client_outcome (object):
   - conversion_prediction: "High/Medium/Low/None"
   - next_steps: array of recommended follow-up actions
   - risks: array of identified risk factors
   - evidence: array of key moments from transcript supporting the prediction

Return ONLY valid JSON matching this structure. Be specific and actionable."""

        return prompt
    
    def _format_category_summary(self, category_summary: Dict[str, List]) -> str:
        """Format category performance summary."""
        lines = []
        for category, markers in category_summary.items():
            total_score = sum(m["score"] for m in markers)
            max_score = sum(m["max_score"] for m in markers)
            percentage = (total_score / max_score * 100) if max_score > 0 else 0
            lines.append(f"- {category}: {total_score}/{max_score} ({percentage:.1f}%)")
        return "\n".join(lines)
    
    def _format_neural_markers_summary(self, markers: List[Dict]) -> str:
        """Format first 10 neural markers for prompt."""
        lines = []
        for m in markers:
            param = m.get("parameter", "Unknown")
            score = m.get("score", 0)
            max_score = m.get("max_score", 0)
            evidence_count = len(m.get("evidence", []))
            lines.append(f"- {param}: {score}/{max_score} ({evidence_count} evidence points)")
        return "\n".join(lines)
    
    def _format_agent_scorecard(
        self,
        scorecard_data: Dict[str, Any],
        neural_markers: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Format agent scorecard with category badges."""
        
        # Calculate category scores from neural markers
        category_scores = {}
        for marker in neural_markers:
            category = marker.get("category", "General")
            if category not in category_scores:
                category_scores[category] = {"total": 0, "max": 0}
            category_scores[category]["total"] += marker.get("score", 0)
            category_scores[category]["max"] += marker.get("max_score", 0)
        
        # Create badge array
        badges = []
        for category, scores in category_scores.items():
            percentage = (scores["total"] / scores["max"] * 100) if scores["max"] > 0 else 0
            badge = "Excellent" if percentage >= 90 else "Good" if percentage >= 75 else "Acceptable" if percentage >= 60 else "Needs Improvement"
            badges.append({
                "category": category,
                "score": scores["total"],
                "max_score": scores["max"],
                "badge": badge
            })
        
        return {
            "category_scores": badges,
            "strengths": scorecard_data.get("strengths", []),
            "improvements": scorecard_data.get("improvements", [])
        }
    
    def _generate_fallback_report(
        self,
        scores_json: Dict[str, Any],
        neural_markers: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate basic fallback report if AI generation fails."""
        
        compliance_index = scores_json.get("compliance_index", 0)
        compliance_label = scores_json.get("compliance_label", "Unknown")
        
        return {
            "overall_summary": f"Call analysis complete. Compliance Index: {compliance_index}/100 ({compliance_label}). {len(neural_markers)} parameters evaluated. See detailed scorecard for breakdown.",
            "agent_scorecard": self._format_agent_scorecard({}, neural_markers),
            "client_outcome": {
                "conversion_prediction": "Medium" if compliance_index >= 60 else "Low",
                "next_steps": ["Review detailed scoring", "Address identified gaps"],
                "risks": ["Incomplete analysis - AI generation failed"],
                "evidence": []
            }
        }
