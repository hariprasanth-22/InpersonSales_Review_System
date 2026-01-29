"""
Auto-generation engine for GPT audit prompts.
Dynamically assembles prompts from uploaded materials, transcript, and audio analysis.
"""

import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)


def build_audit_prompt(
    transcript_text: str,
    speaker_segments: List[Dict[str, Any]],
    audio_insights: Dict[str, Any],
    project_materials: Dict[str, Any]
) -> str:
    """
    Auto-generate a comprehensive GPT audit prompt from all available inputs.

    Args:
        transcript_text: Full transcript text
        speaker_segments: List of speaker segments with timing
        audio_insights: Audio analysis insights (sentiment, tone, etc.)
        project_materials: Structured materials from material_processor

    Returns:
        Complete GPT prompt string ready for OpenAI API
    """

    # Extract materials
    call_script = project_materials.get("call_script", [])
    reckoner = project_materials.get("reckoner", [])
    rubric = project_materials.get("rubric", {})

    # Build prompt sections
    prompt_parts = []

    # System role
    prompt_parts.append("You are an expert call quality auditor for real estate pre-sales calls.")

    # Full transcript
    prompt_parts.append("\n# FULL TRANSCRIPT")
    prompt_parts.append(transcript_text)

    # Speaker segments with timestamps
    if speaker_segments:
        prompt_parts.append("\n# SPEAKER SEGMENTS WITH TIMESTAMPS")
        for segment in speaker_segments:
            speaker = segment.get("speaker", "Unknown")
            start_time = segment.get("start_time", 0)
            end_time = segment.get("end_time", start_time)
            text = segment.get("text", "").strip()

            start_str = _format_time(start_time)
            end_str = _format_time(end_time)
            prompt_parts.append(f"{speaker} [{start_str} - {end_str}]: {text}")

    # Audio insights
    if audio_insights:
        prompt_parts.append("\n# AUDIO ANALYSIS INSIGHTS")
        for key, value in audio_insights.items():
            if isinstance(value, (list, dict)):
                prompt_parts.append(f"{key.upper()}: {value}")
            else:
                prompt_parts.append(f"{key.upper()}: {value}")

    # Expected call flow from call_script
    if call_script:
        prompt_parts.append("\n# EXPECTED CALL FLOW (CALL SCRIPT)")
        for i, section in enumerate(call_script, 1):
            prompt_parts.append(f"## Step {i}: {section}")

    # Authorized facts from reckoner
    if reckoner:
        prompt_parts.append("\n# AUTHORIZED FACTS (READY RECKONER - SOURCE OF TRUTH)")
        prompt_parts.append("CRITICAL: These facts are the ONLY authorized source of truth.")
        prompt_parts.append("Any information contradicting these facts must be penalized.")
        for i, fact in enumerate(reckoner, 1):
            prompt_parts.append(f"{i}. {fact}")

    # Scoring rubric rules
    if rubric:
        prompt_parts.append("\n# SCORING RUBRIC")
        prompt_parts.append(f"Title: {rubric.get('title', 'Quality Audit Rubric')}")

        categories = rubric.get('categories', [])

        # Handle case where categories might be a dict or invalid type
        if isinstance(categories, dict):
            logger.info(f"Categories is dict with keys {list(categories.keys())}, converting to list")
            categories = list(categories.values())
        elif not isinstance(categories, list):
            logger.warning(f"Categories is not a list or dict: {type(categories)}, skipping category details")
            categories = []
        
        for category in categories:
            # Skip non-dict items
            if not isinstance(category, dict):
                logger.warning(f"Category is not a dict: {type(category)}, skipping")
                continue
                
            cat_name = category.get('name', '')
            cat_desc = category.get('description', '')
            cat_max = category.get('max_points', 0)

            prompt_parts.append(f"\n## {cat_name} (Max: {cat_max} points)")
            prompt_parts.append(f"Description: {cat_desc}")

            sub_params = category.get('sub_parameters', [])
            for sub_param in sub_params:
                param_id = sub_param.get('id', '')
                param_name = sub_param.get('name', '')
                param_max = sub_param.get('max_points', 0)
                param_desc = sub_param.get('description', '')

                prompt_parts.append(f"\n### {param_name} (ID: {param_id}, Max: {param_max} points)")
                prompt_parts.append(f"Description: {param_desc}")

                # Scoring guide
                scoring_guide = sub_param.get('scoring_guide', {})
                if scoring_guide:
                    prompt_parts.append("Scoring Guide:")
                    for score, guide_text in sorted(scoring_guide.items(), key=lambda x: int(x[0]) if str(x[0]).isdigit() else 0, reverse=True):
                        prompt_parts.append(f"  {score} points: {guide_text}")

                # Evidence requirements
                evidence_req = sub_param.get('evidence_required', [])
                if evidence_req:
                    prompt_parts.append("Evidence Required:")
                    for req in evidence_req:
                        prompt_parts.append(f"  - {req}")

                # Validation rules
                validation_rules = sub_param.get('validation_rules', [])
                if validation_rules:
                    prompt_parts.append("Validation Rules:")
                    for rule in validation_rules:
                        prompt_parts.append(f"  - {rule}")

        # If no categories were processed, add default rubric structure
        if not categories:
            logger.warning("No categories processed, adding default rubric structure")
            prompt_parts.append("\n## DEFAULT RUBRIC PARAMETERS")
            prompt_parts.append("Since rubric categories could not be loaded, evaluate against these standard parameters:")
            prompt_parts.append("- Greeting & Introduction (brand mention, self-introduction, purpose)")
            prompt_parts.append("- Project Knowledge (location, pricing, plot sizes, amenities, approvals)")
            prompt_parts.append("- Objection Handling (addressing customer concerns)")
            prompt_parts.append("- Follow-up & Closing (site visit invitation, next steps)")
            prompt_parts.append("- Professionalism (tone, language, active listening)")
            prompt_parts.append("- Call Control (two-way conversation, engagement)")

    # Critical instructions
    prompt_parts.append("""
# CRITICAL AUDIT INSTRUCTIONS

## EVIDENCE-BASED SCORING (MANDATORY)
- EVERY score MUST be backed by explicit evidence from the transcript
- ALL evidence MUST include EXACT TIMESTAMPS [MM:SS - MM:SS]
- NO EXCEPTIONS: Every quote, behavior, or statement MUST have a timestamp
- Quote verbatim or paraphrase very closely
- If evidence is weak or absent, score must be lower
- CRITICAL: If you cannot find evidence with a verifiable timestamp, you MUST score lower

## NO HALLUCINATION (CRITICAL)
- Only score what is explicitly present in the transcript
- Never invent evidence or assume behaviors occurred
- If you cannot find clear evidence, state "No evidence found" and score accordingly
- Uncertainty = lower score, not assumed success

## PROJECT KNOWLEDGE VALIDATION (CRITICAL)
- Strictly validate ALL factual statements against the Ready Reckoner facts provided
- These facts are the ONLY authorized source of truth
- Critical errors result in 0 score for project_knowledge_accuracy:
  - Wrong project name
  - Pricing outside authorized ranges
  - Plot sizes below minimum authorized
  - Wrong approvals or major location errors
- Even ONE critical error = 0 score for project_knowledge_accuracy

## CALLING SCRIPT ADHERENCE
- The call script shows the IDEAL flow, not mandatory exact wording
- Evaluate if agent achieved the INTENT and STRUCTURE of the script
- Allow natural variations, different ordering, Tamil-English mixing
- Focus on whether key elements were covered, not exact phrases

## AUDIO ANALYSIS INTEGRATION
- Consider audio insights for tone, sentiment, and engagement validation
- Audio analysis should support, not contradict, transcript-based scoring
- Use audio insights to validate rubric parameters like tone_modulation and professionalism

## GRANULAR SCORING SYSTEM
- Use the full range 0 to max points per parameter
- Scores should reflect QUALITY and COMPLETENESS of execution
- Award partial credit for partial execution
- NA (Not Applicable) = -1: When a parameter is genuinely not applicable, mark it as NA by setting score to -1, which automatically awards FULL maximum points

## FATAL PARAMETERS (CRITICAL GATING)
The following parameters are FATAL - if ANY of them score 0, the entire quality score will be set to 0:
1. Introduction of brand (brand_intro): Brand name must be mentioned
2. No False Commitment / No Wrong Information (project_knowledge_accuracy): Agent must provide accurate information
3. Professional Behaviour (professional): Agent must maintain professional conduct
4. Avoid being Rude and Unprofessional (tone_voice_modulation): Agent must not be rude or unprofessional

IMPORTANT: These fatal parameters are evaluated normally and contribute to scoring, BUT if any of them scores 0, the final total score will automatically be set to 0 regardless of other parameter scores.

## CULTURAL AND LINGUISTIC CONTEXT
- Tamil-English code-mixing is NORMAL and acceptable
- Do NOT penalize for natural language mixing common in regional calls
- Focus on clarity, professionality, and effectiveness, not language purity
- Only mark down if mixing creates actual communication problems

## OBJECTION HANDLING - BROAD DEFINITION (CRITICAL)
- Objections include ANY customer resistance, concerns, or pushback - not just about property/pricing
- Types of objections: property-related, process-related, information-related, service-related, requirement-related, implicit objections
- Mark as NA ONLY if customer showed ZERO concerns, questions, resistance, or hesitation of ANY kind throughout entire call (extremely rare)
- Do NOT mark as NA if customer raised any questions that weren't fully answered, expressed frustration, was redirected to another team, showed skepticism, or had any form of resistance

# LOGIC TRACE REQUIREMENTS
Provide a step-by-step reasoning process showing how you evaluated the call. Include these steps:
1. Initial assessment of call quality and structure
2. Parameter-by-parameter evaluation with evidence gathering
3. Project knowledge validation against provided materials
4. Score calculation and fatal parameter checking
5. Final verdict determination

# YOUR TASK
Evaluate the transcript against EACH parameter in the rubric and assign a score from 0 to max points.

For EACH parameter, provide the evaluation data.

Then, calculate the total score by summing all parameter scores (handle fatal parameters: if any fatal parameter scores 0, set total_score to 0).

Provide a verdict: 'PASS' if total_score >= 70, 'FAIL' if total_score < 50, 'CONDITIONAL PASS' if 50 <= total_score < 70.

Structure your response as a JSON object with summary, neural_markers, and logic_trace.

# OUTPUT FORMAT
Respond with a single JSON object with this exact structure:
{
  "summary": {
    "total_score": number,
    "verdict": string
  },
  "neural_markers": [
    {
      "category": string,
      "parameter": string,
      "score": number,
      "max_score": number,
      "evidence": [
        {
          "timestamp": string,
          "text": string
        }
      ]
    }
  ],
  "logic_trace": [
    {
      "step": string,
      "reasoning": string
    }
  ]
}
For neural_markers, include ALL parameters from the rubric, with their category, parameter name, score, max_score, and evidence array with timestamps and text.
For logic_trace, provide 5-7 steps showing your evaluation process.
""")

    # Join all parts
    full_prompt = "\n".join(prompt_parts)

    logger.info(f"Generated auto-prompt with {len(full_prompt)} characters")
    return full_prompt


def _format_time(seconds: float) -> str:
    """Format seconds as MM:SS."""
    try:
        s = float(seconds)
    except (TypeError, ValueError):
        return "0:00"
    if s < 0:
        s = 0
    minutes = int(s // 60)
    secs = int(s % 60)
    return f"{minutes}:{secs:02d}"
