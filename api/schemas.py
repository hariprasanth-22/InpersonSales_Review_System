"""
Pydantic models and schemas for API requests and responses.
"""

from typing import List, Optional
from pydantic import BaseModel


class SpeakerSegment(BaseModel):
    """Model for a speaker segment with timing information."""
    speaker: str
    start_time: float
    end_time: float
    text: str


class TranscriptionResponse(BaseModel):
    """Response model for transcription."""
    transcription: str
    speaker_segments: List[SpeakerSegment]
    language_code: Optional[str] = None
    duration: Optional[float] = None


# ============================================================
# Scoring Response Models (NEW - for data contract compliance)
# ============================================================

class MetricScore(BaseModel):
    """Individual metric score with evidence."""
    metric_id: str
    metric_name: str
    label: str                 # Good / Neutral / Bad
    score: int
    max_score: int
    status: str                # PASS / WARNING / FAIL
    evidence: Optional[str] = None


class MetricDistribution(BaseModel):
    """Distribution of metrics across quality levels."""
    good: int = 0
    neutral: int = 0
    bad: int = 0


class LogicTrace(BaseModel):
    """Explainability trace for scoring decisions."""
    criterion_id: str
    decision: str
    evidence: Optional[str] = None
    rule: Optional[str] = None


class ScoringResponse(BaseModel):
    """Comprehensive scoring response with metrics and distribution."""
    compliance_index: int
    total_score: int
    total_points: int
    percentage: float
    metrics: List[MetricScore]
    metric_distribution: MetricDistribution
    logic_trace: List[LogicTrace]


# ============================================================
# Report Response Models (NEW - for data contract compliance)
# ============================================================

class AgentSummary(BaseModel):
    """Summary of agent performance."""
    well_performed: List[str]
    areas_of_improvement: List[str]


class ReportSummaries(BaseModel):
    """Comprehensive report summaries."""
    overall_summary: str
    agent_summary: AgentSummary
    client_summary: str
    logic_trace: Optional[List[LogicTrace]] = []


class ReportResponse(BaseModel):
    """Complete report response."""
    summaries: ReportSummaries
    transcript_available: bool
    score_available: bool
