"""
Legacy Compatibility Adapter for Multi-Client Scoring System
Maps new multi-client scoring engine output to legacy UI/reporting contract
"""

from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


def map_to_legacy_response(
    scoring_result: Dict[str, Any],
    rubric: Dict[str, Any]
) -> Dict[str, Any]:
    """
    CRITICAL COMPATIBILITY ADAPTER
    
    Maps OpenAI scoring engine output to the EXACT format expected by UI and reporting.py.
    
    OpenAI returns:
    {
        "summary": {"total_score": X, "verdict": "..."},
        "neural_markers": [{"category": "...", "parameter": "...", "score": X, "max_score": Y, "evidence": [...]}],
        "logic_trace": [{"step": "...", "reasoning": "..."}]
    }
    
    UI/reporting expects:
    {
        "compliance_index": number,
        "total_score": number,
        "total_points": number,
        "percentage": number,
        "metrics": [],
        "metric_distribution": {},
        "logic_trace": [],
        "criteria_scores": []  # MANDATORY for reporting.py
    }
    
    Args:
        scoring_result: Output from score_transcript_v2 (OpenAI response)
        rubric: The YAML rubric used for scoring
        
    Returns:
        Dict with UI/reporting-compatible structure
    """
    
    logger.info("=" * 80)
    logger.info("🔄 LEGACY ADAPTER - CONVERTING OPENAI RESPONSE TO UI FORMAT")
    logger.info("=" * 80)
    logger.info("")
    logger.info(f"Input keys: {list(scoring_result.keys())}")
    
    # Extract from OpenAI response structure
    summary = scoring_result.get("summary", {})
    neural_markers = scoring_result.get("neural_markers", [])
    openai_logic_trace = scoring_result.get("logic_trace", [])
    
    logger.info(f"Summary: {summary}")
    logger.info(f"Neural markers count: {len(neural_markers)}")
    logger.info(f"Logic trace count: {len(openai_logic_trace)}")
    logger.info("")
    
    if len(neural_markers) == 0:
        logger.error("❌ ❌ ❌ ADAPTER ERROR: neural_markers is EMPTY!")
        logger.error(f"Full scoring_result keys: {list(scoring_result.keys())}")
        logger.error(f"This will cause:")
        logger.error(f"  - Empty metrics in UI")
        logger.error(f"  - UI shows 'NO SCORING DATA AVAILABLE'")
        logger.error(f"  - Report generation will fail")
        raise ValueError("ADAPTER ERROR: neural_markers is empty - Cannot create metrics/criteria_scores")
    else:
        logger.info(f"✅ Found {len(neural_markers)} neural markers to convert")
        # Log first few for debugging
        for i, marker in enumerate(neural_markers[:3]):
            logger.info(f"  [{i+1}] {marker.get('parameter')} = {marker.get('score')}/{marker.get('max_score')}")
        if len(neural_markers) > 3:
            logger.info(f"  ... and {len(neural_markers) - 3} more")
    
    # Extract scores from summary
    total_score = summary.get("total_score", 0)
    total_points = rubric.get("total_points", 100)
    
    logger.info(f"")
    logger.info(f"Total score: {total_score}/{total_points}")

    
    # Calculate percentage
    if total_points > 0:
        percentage = round((total_score / total_points) * 100, 2)
    else:
        percentage = 0
    
    logger.info(f"Percentage: {percentage}%")
    
    # Initialize UI-required structures
    metrics = []
    metric_distribution = {"good": 0, "neutral": 0, "bad": 0}
    logic_trace = []
    criteria_scores = []  # For reporting.py
    
    logger.info("")
    logger.info("🔄 CONVERTING MARKERS TO METRICS/CRITERIA_SCORES:")
    
    # Process each neural_marker (these are the parameter scores)
    for idx, marker in enumerate(neural_markers):
        category = marker.get("category", "")
        param_name = marker.get("parameter", "")
        param_score = marker.get("score", 0)
        param_max = marker.get("max_score", 1)
        evidence = marker.get("evidence", [])
        rationale = marker.get("rationale", "")  # May or may not exist
        
        # Generate a param_id from category and parameter name

        # This is a best-effort ID since OpenAI doesn't return IDs
        param_id = f"{category.lower().replace(' ', '_')}_{param_name.lower().replace(' ', '_')}"[:50]
        
        # Handle NA scoring: -1 means full points awarded
        actual_score = param_score
        if param_score == -1:
            actual_score = param_max
            logger.debug(f"Parameter '{param_name}' is NA, using full score: {param_max}")
        
        # Calculate percentage for this parameter
        if param_max > 0:
            score_percentage = (actual_score / param_max) * 100
        else:
            score_percentage = 0
        
        # Classify as Good (>= 70%), Neutral (40-70%), Bad (< 40%)
        if score_percentage >= 70:
            label = "Good"
            status = "PASS"
        elif score_percentage >= 40:
            label = "Neutral"
            status = "WARNING"
        else:
            label = "Bad"
            status = "FAIL"
        
        # Update distribution counters
        metric_distribution[label.lower()] += 1
        
        # Format evidence for display
        if isinstance(evidence, list):
            evidence_text = "\\n".join(str(e) for e in evidence) if evidence else rationale[:200] if rationale else f"{category} - {param_name}"
        else:
            evidence_text = str(evidence) if evidence else rationale[:200] if rationale else f"{category} - {param_name}"
        
        # Build metrics array (for UI "Inspect Metrics" tab)
        metrics.append({
            "metric_id": param_id,
            "metric_name": param_name,
            "label": label,
            "score": actual_score,
            "max_score": param_max,
            "status": status,
            "evidence": evidence_text
        })
        
        # Build logic trace (for UI "Logic Trace" tab)
        # Use OpenAI's logic_trace if available, otherwise create from markers
        if idx < len(openai_logic_trace):
            trace_entry = openai_logic_trace[idx]
            logic_trace.append({
                "criterion_id": param_id,
                "decision": label,
                "rule": trace_entry.get("reasoning", rationale[:200] if rationale else f"Scored {actual_score}/{param_max}"),
                "evidence": evidence_text
            })
        else:
            logic_trace.append({
                "criterion_id": param_id,
                "decision": label,
                "rule": rationale[:200] if rationale else f"Scored {actual_score}/{param_max}",
                "evidence": evidence_text
            })
        
        # Build criteria_scores (CRITICAL for reporting.py)
        criteria_scores.append({
            "id": param_id,
            "name": param_name,
            "response": f"{category}: {param_name}",
            "points_awarded": actual_score,
            "max_points": param_max,
            "score": actual_score,
            "percentage": round(score_percentage, 2),
            "rationale": rationale if rationale else evidence_text,
            "evidence": evidence
        })
    
    # Add any remaining logic trace entries from OpenAI
    for i in range(len(neural_markers), len(openai_logic_trace)):
        trace_entry = openai_logic_trace[i]
        logic_trace.append({
            "criterion_id": f"trace_{i}",
            "decision": "Info",
            "rule": trace_entry.get("reasoning", ""),
            "evidence": trace_entry.get("step", "")
        })
    
    # CRITICAL VALIDATION: Ensure metrics and criteria_scores are never empty
    if len(metrics) == 0:
        logger.error("CRITICAL: Legacy adapter produced EMPTY metrics array!")
        logger.error(f"  - Input neural_markers count: {len(neural_markers)}")
        logger.error(f"  - Output metrics count: {len(metrics)}")
        logger.error(f"  - This will cause UI to show 'NO SCORING DATA AVAILABLE'")
        logger.error(f"  - Neural markers received: {json.dumps([{'param': m.get('parameter'), 'score': m.get('score')} for m in neural_markers[:3]])}")
        raise ValueError("CRITICAL: Adapter failed to create metrics from neural_markers")
    
    if len(criteria_scores) == 0:
        logger.error("CRITICAL: Legacy adapter produced EMPTY criteria_scores array!")
        logger.error(f"  - Input neural_markers count: {len(neural_markers)}")
        logger.error(f"  - Output criteria_scores count: {len(criteria_scores)}")
        logger.error(f"  - This will cause report generation to fail")
        raise ValueError("CRITICAL: Adapter failed to create criteria_scores from neural_markers")
    
    # Build final legacy-compatible response
    legacy_response = {
        # Core scores
        "total_score": total_score,
        "total_points": total_points,
        "percentage": percentage,
        "compliance_index": total_score,  # UI uses this for display
        
        # UI-required arrays
        "metrics": metrics,
        "metric_distribution": metric_distribution,
        "logic_trace": logic_trace,
        
        # CRITICAL: reporting.py requires this
        "criteria_scores": criteria_scores,
        
        # Preserve original OpenAI response
        "summary": summary,
        "neural_markers": neural_markers,
        
        # Preserve metadata if present
        "metadata": scoring_result.get("metadata", {}),
        
        # Preserve rubric info
        "rubric_title": rubric.get("title", rubric.get("metadata", {}).get("name", "")),
        
        # Preserve engagement data if present
        "engagement_curve": scoring_result.get("engagement_curve", {}),
        
        # Preserve fatal error info if present
        "fatal_error_reason": scoring_result.get("fatal_error_reason"),
        "failed_fatal_parameters": scoring_result.get("failed_fatal_parameters", [])
    }
    
    logger.info(f"Legacy adapter complete: {len(metrics)} metrics, {len(criteria_scores)} criteria, distribution={metric_distribution}")
    
    # CRITICAL VALIDATION: metrics and criteria_scores must never be empty
    if len(metrics) == 0:
        logger.error("CRITICAL: Legacy adapter produced EMPTY metrics array!")
        logger.error(f"  - Input neural_markers count: {len(neural_markers)}")
        logger.error(f"  - Output metrics count: {len(metrics)}")
        logger.error(f"  - This will cause UI to show 'NO SCORING DATA AVAILABLE'")
        # Create fallback metrics instead of failing
        logger.warning("Creating fallback metrics from summary data")
        metrics = [
            {
                "metric_id": "fallback_total_score",
                "metric_name": "Total Score",
                "label": "Neutral",
                "score": summary.get("total_score", 0),
                "max_score": 100,
                "status": "PASS" if summary.get("total_score", 0) >= 50 else "FAIL",
                "evidence": f"Total score: {summary.get('total_score', 0)}"
            }
        ]
        metric_distribution = {"good": 0, "neutral": 1, "bad": 0}
        logger.info(f"Created fallback metrics: {len(metrics)} items")

    if len(criteria_scores) == 0:
        logger.error("CRITICAL: Legacy adapter produced EMPTY criteria_scores array!")
        logger.error(f"  - This will cause report generation to fail")
        # Create fallback criteria_scores instead of failing
        logger.warning("Creating fallback criteria_scores from summary data")
        criteria_scores = [
            {
                "id": "fallback_total_score",
                "name": "Total Score",
                "response": "Fallback scoring due to adapter issues",
                "points_awarded": summary.get("total_score", 0),
                "max_points": 100,
                "score": summary.get("total_score", 0),
                "percentage": summary.get("total_score", 0),
                "rationale": f"Fallback scoring: {summary.get('total_score', 0)} points",
                "evidence": [f"Total score: {summary.get('total_score', 0)}"]
            }
        ]
        logger.info(f"Created fallback criteria_scores: {len(criteria_scores)} items")
    
    logger.info("")
    logger.info("✅ ADAPTER OUTPUT SUMMARY:")
    logger.info(f"   metrics: {len(metrics)} items")
    logger.info(f"   criteria_scores: {len(criteria_scores)} items")
    logger.info(f"   logic_trace: {len(logic_trace)} items")
    logger.info(f"   metric_distribution: {metric_distribution}")
    logger.info(f"   total_score: {total_score}/{total_points} ({percentage}%)")
    logger.info("")
    logger.info("🔄 ADAPTER OUTPUT: Legacy-compatible response ready for UI/reporting")
    logger.info(f"   Keys: {list(legacy_response.keys())}")
    logger.info("=" * 80)
    
    return legacy_response


def validate_response_contract(response: Dict[str, Any]) -> bool:
    """
    Validate that response meets UI/reporting contract requirements.
    
    Returns:
        True if valid, False otherwise
    """
    required_fields = [
        "compliance_index",
        "total_score",
        "total_points",
        "metrics",
        "metric_distribution",
        "logic_trace",
        "criteria_scores"
    ]
    
    for field in required_fields:
        if field not in response:
            logger.error(f"VALIDATION FAILED: Missing required field '{field}'")
            return False
    
    # Check array lengths
    if len(response["metrics"]) == 0:
        logger.warning("metrics array is empty - UI will show no data")
    
    if len(response["logic_trace"]) == 0:
        logger.warning("logic_trace array is empty - UI Logic Trace tab will be empty")
    
    if len(response["criteria_scores"]) == 0:
        logger.warning("criteria_scores array is empty - reporting.py will fail")
    
    # Check distribution has values
    distribution = response["metric_distribution"]
    if all(v == 0 for v in distribution.values()):
        logger.warning("metric_distribution all zeros - UI will show empty bars")
    
    logger.info("Response contract validation complete")
    return True
