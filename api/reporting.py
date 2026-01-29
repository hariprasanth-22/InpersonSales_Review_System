"""
Report generation service.

This module generates a high‑level qualitative report from:
- the full transcript (with optional speaker segments)
- the detailed scoring output from `scoring.score_transcript`.

The report focuses on:
- overall summary of the call
- agent summary (well‑performed areas & areas of improvement)
- client summary.
"""

import logging
from typing import Dict, Any

from openai import OpenAI

from .config import OPENAI_API_KEY, OPENAI_MODEL, AZURE_ENDPOINT

logger = logging.getLogger(__name__)


def _build_report_prompt(transcript_data: Dict[str, Any], score_data: Dict[str, Any]) -> str:
    """Create a prompt for OpenAI to generate structured call summaries."""
    transcript = transcript_data.get("transcription", "").strip()
    speaker_segments = transcript_data.get("speaker_segments", [])

    criteria_scores = score_data.get("criteria_scores", [])

    # Compact view of scores to keep prompt smaller but informative
    scores_text_lines = []
    for c in criteria_scores:
        scores_text_lines.append(
            f"- {c.get('name', c.get('id'))} (ID: {c.get('id')}): "
            f"Response={c.get('response')}, "
            f"Points={c.get('points_awarded')}/{c.get('max_points')}"
        )
    scores_text = "\n".join(scores_text_lines)

    # Speaker segments text (optional, helps distinguish agent vs client)
    segments_lines = []
    for seg in speaker_segments[:200]:  # safety cap
        speaker = seg.get("speaker", "Unknown")
        start = seg.get("start_time", 0.0)
        end = seg.get("end_time", start)
        text = str(seg.get("text", "")).strip()
        segments_lines.append(
            f"- {speaker} [{start:.1f}s - {end:.1f}s]: {text}"
        )
    segments_text = "\n".join(segments_lines) if segments_lines else "Not available"

    prompt = f"""
You are an expert QA coach for pre‑sales real estate calls.
You will receive:
- The full call transcript.
- Optional speaker segments (who spoke when and what).
- A structured scoring output across multiple quality parameters.

Based on this, generate THREE concise but information‑rich summaries:
1) overall_summary: Overall narrative of the call, including call purpose, flow, and outcome.
2) agent_summary:
   - well_performed: 3–6 short bullet points describing what the AGENT did well, grounded in the scores and transcript.
   - areas_of_improvement: 3–6 short bullet points describing what the AGENT should improve.
3) client_summary: Short summary (2–5 sentences) about the CLIENT’s behaviour, interest level, objections and final stance.

IMPORTANT GUIDELINES:
- Use simple, direct language that can be shown as‑is in a UI.
- Refer to the agent as "agent" or "associate" and to the other party as "customer" or "client".
- Use the scoring to guide emphasis (high‑scoring areas → strengths, low‑scoring areas → improvements) but always ground statements in the transcript behaviour.
- Do NOT quote excessively; paraphrase where possible.
- Keep each bullet point or sentence focused on a single clear idea.
- You may highlight only the MOST IMPORTANT words or short phrases by wrapping them in Markdown-style bold markers, e.g. **strong rapport building**, **project knowledge inaccurate**, **customer clearly disinterested**. Do not overuse bold; reserve it for the truly key ideas.

RETURN FORMAT (STRICT):
Return ONLY a single JSON object with this exact shape:
{{
  "overall_summary": "string",
  "agent_summary": {{
    "well_performed": ["string", "string", "..."],
    "areas_of_improvement": ["string", "string", "..."]
  }},
  "client_summary": "string"
}}

=== SCORING DATA (for context) ===
Total Score: {score_data.get('total_score')}/{score_data.get('total_points')} ({score_data.get('percentage')}%)
Criteria:
{scores_text}

=== SPEAKER SEGMENTS (optional) ===
{segments_text}

=== FULL TRANSCRIPT ===
{transcript}
"""
    return prompt


def generate_report(transcript_data: Dict[str, Any], score_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate a qualitative report from transcript and score data.

    Args:
        transcript_data: Dictionary containing transcription data
            Expected keys:
                - transcription: Full transcript text
                - speaker_segments: List of speaker segments with timing
        score_data: Dictionary from `score_transcript` with scoring data

    Returns:
        Dictionary with report:
        {
          "summaries": {
             "overall_summary": "...",
             "agent_summary": {
                 "well_performed": [...],
                 "areas_of_improvement": [...]
             },
             "client_summary": "..."
          },
          // basic flags kept for backward‑compatibility
          "transcript_available": bool,
          "score_available": bool
        }
    """
    logger.info("Generating report from transcript and scores")

    if not OPENAI_API_KEY:
        raise ValueError("AZURE_KEY or OPENAI_API_KEY environment variable is not set")

    transcript = transcript_data.get("transcription", "")
    if not transcript or not transcript.strip():
        raise ValueError("Transcript is empty or missing for report generation")

    if not score_data:
        raise ValueError("Score data is required for report generation")

    # Use Azure OpenAI endpoint if configured
    client = OpenAI(
        api_key=OPENAI_API_KEY,
        base_url=AZURE_ENDPOINT
    )

    prompt = _build_report_prompt(transcript_data, score_data)

    try:
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an expert QA coach generating concise, structured summaries "
                        "for a call review dashboard. Respond ONLY with a single JSON object "
                        "matching the specified schema."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            response_format={"type": "json_object"},
        )

        content = response.choices[0].message.content

        import json

        summaries = json.loads(content or "{}")

        # Minimal sanity fallback to avoid crashing UI
        if not isinstance(summaries, dict):
            raise ValueError("Report JSON is not an object")

        logger.info("Report generation completed successfully")

        # Include logic_trace and neural_markers in the report output
        logic_trace = score_data.get("logic_trace", [])
        neural_markers = score_data.get("neural_markers", [])
        summaries["logic_trace"] = logic_trace

        return {
            "summaries": summaries,
            "neural_markers": neural_markers,  # Pass through from scoring
            "logic_trace": logic_trace,        # Pass through from scoring
            "transcript_available": bool(transcript_data.get("transcription")),
            "score_available": bool(score_data),
        }

    except Exception as e:
        logger.error(f"Error generating report with OpenAI: {e}")
        # Fail gracefully but keep compatibility fields
        # CRITICAL: Still include neural_markers and logic_trace even on error
        neural_markers = score_data.get("neural_markers", [])
        logic_trace = score_data.get("logic_trace", [])
        
        return {
            "summaries": {
                "overall_summary": "Report generation failed.",
                "agent_summary": {
                    "well_performed": [],
                    "areas_of_improvement": [],
                },
                "client_summary": "Could not generate client summary due to an internal error.",
            },
            "neural_markers": neural_markers,  # Pass through even on error
            "logic_trace": logic_trace,        # Pass through even on error
            "transcript_available": bool(transcript_data.get("transcription")),
            "score_available": bool(score_data),
            "error": str(e),
        }


def transform_to_frontend_format(report_data: Dict[str, Any], score_data: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Transform internal report format to frontend-expected format.
    
    Frontend expects:
    {
        "engagement_curve": {"summary": str, "sentiment": str, "graph": [numbers]},
        "agent_scorecard": {"core_competencies": [str], "improvements": [str]},
        "client_outcome": {"summary": str, "intent": str, "risk": str}
    }
    """
    summaries = report_data.get("summaries", {})
    
    # Determine sentiment from score data
    sentiment = "AWAITING DATA"
    if score_data:
        percentage = score_data.get("percentage", 0)
        if percentage >= 80:
            sentiment = "STABLE / POSITIVE"
        elif percentage >= 60:
            sentiment = "STABLE / NEUTRAL"
        else:
            sentiment = "NEEDS IMPROVEMENT"
    
    # Determine intent from summary text
    intent = "PENDING"
    client_summary = summaries.get("client_summary", "")
    if "satisfied" in client_summary.lower() or "resolved" in client_summary.lower():
        intent = "RESOLVED"
    elif "unresolved" in client_summary.lower() or "escalat" in client_summary.lower():
        intent = "UNRESOLVED"
    elif "partial" in client_summary.lower():
        intent = "PARTIALLY RESOLVED"
    
    # Determine risk from score data
    risk = "UNKNOWN"
    if score_data:
        percentage = score_data.get("percentage", 0)
        if percentage >= 80:
            risk = "NONE"
        elif percentage >= 60:
            risk = "LOW"
        elif percentage >= 40:
            risk = "MEDIUM"
        else:
            risk = "HIGH"
    
    # Extract sentiment graph from engagement curve if available
    sentiment_graph = [30, 45, 60, 50, 85, 95, 80, 70, 90, 100]  # Default
    if score_data and "engagement_curve" in score_data:
        curve_data = score_data["engagement_curve"]
        if "sentiment_trace" in curve_data:
            sentiment_graph = curve_data["sentiment_trace"]
    
    agent_summary = summaries.get("agent_summary", {})
    
    return {
        "engagement_curve": {
            "summary": summaries.get("overall_summary", "Upload audio and materials to generate engagement analysis."),
            "sentiment": sentiment,
            "graph": sentiment_graph
        },
        "agent_scorecard": {
            "core_competencies": agent_summary.get("well_performed", []),
            "improvements": agent_summary.get("areas_of_improvement", [])
        },
        "client_outcome": {
            "summary": client_summary or "Upload audio and materials to analyze client interaction.",
            "intent": intent,
            "risk": risk
        },
        # Also include original data for compatibility
        "summaries": summaries,
        "neural_markers": report_data.get("neural_markers", []),
        "logic_trace": report_data.get("logic_trace", [])
    }
