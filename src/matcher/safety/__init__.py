"""Week 4 fairness and prompt guardrails placeholder."""
from src.matcher.safety.guardrails import (
    GroundedFeedback,
    build_offline_feedback,
    enforce_grounded_output,
    redact_pii,
    run_safety_pipeline,
    sanitize_prompt_injection,
)

__all__ = [
    "GroundedFeedback",
    "build_offline_feedback",
    "enforce_grounded_output",
    "redact_pii",
    "run_safety_pipeline",
    "sanitize_prompt_injection",
]