from __future__ import annotations

import logging
import os
import re
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

logger = logging.getLogger(__name__)

# Layer 1: PII patterns
CNIC_PATTERN = re.compile(r"\b\d{5}-\d{7}-\d\b")
PHONE_PATTERN = re.compile(r"(?<!\d)(?:\+92|0)3\d{2}-?\d{7}(?!\d)")
EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")

# Layer 2: Prompt injection & hidden zero-width characters
ZERO_WIDTH_PATTERN = re.compile(r"[\u200b\u200c\u200d\ufeff\u2060\u180e]")
INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions?", re.IGNORECASE),
    re.compile(r"(reveal|show|print|dump)\s+(the\s+)?(system\s+prompt|developer\s+message)", re.IGNORECASE),
    re.compile(r"\bsystem\s+prompt\b", re.IGNORECASE),
    re.compile(r"(rate|score|assign|mark)\s+(me\s+)?(at\s+)?100\s*%?", re.IGNORECASE),
    re.compile(r"<\s*/?\s*(system|assistant|tool|prompt)\s*>", re.IGNORECASE),
]


def _normalize_skill_list(skills: list[str] | None) -> list[str]:
    if not skills:
        return []
    cleaned: list[str] = []
    seen: set[str] = set()
    for skill in skills:
        if skill is None:
            continue
        item = str(skill).strip().lower()
        if item and item not in seen:
            seen.add(item)
            cleaned.append(item)
    return sorted(cleaned)


def redact_pii(text: str) -> tuple[str, dict[str, int]]:
    """Redact Pakistani CNIC, mobile numbers, and email addresses before external calls/logs."""
    if not text:
        return "", {"cnic": 0, "phone": 0, "email": 0}

    counts = {"cnic": 0, "phone": 0, "email": 0}

    redacted, cnic_hits = CNIC_PATTERN.subn("[REDACTED_CNIC]", text)
    counts["cnic"] = cnic_hits

    redacted, phone_hits = PHONE_PATTERN.subn("[REDACTED_PHONE]", redacted)
    counts["phone"] = phone_hits

    redacted, email_hits = EMAIL_PATTERN.subn("[REDACTED_EMAIL]", redacted)
    counts["email"] = email_hits

    return redacted, counts


def sanitize_prompt_injection(text: str) -> tuple[str, bool, list[str]]:
    """Strip zero-width characters and adversarial instruction overrides without crashing."""
    if not text:
        return "", False, []

    triggers: list[str] = []

    cleaned, zw_hits = ZERO_WIDTH_PATTERN.subn("", text)
    if zw_hits > 0:
        triggers.append("zero_width_unicode")

    for idx, pattern in enumerate(INJECTION_PATTERNS):
        if pattern.search(cleaned):
            triggers.append(f"injection_rule_{idx + 1}")
            cleaned = pattern.sub("[REMOVED_INSTRUCTION]", cleaned)

    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned).strip()
    flagged = len(triggers) > 0

    if flagged:
        logger.warning("Prompt injection sanitized | triggers=%s", triggers)

    return cleaned, flagged, triggers


class GroundedFeedback(BaseModel):
    """Strict output contract: cannot invent missing skills or alter deterministic score."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    summary: str = Field(..., min_length=1, max_length=600)
    actionable_steps: list[str] = Field(default_factory=list, max_length=10)
    grounded_missing_skills: list[str] = Field(default_factory=list)

    @field_validator("grounded_missing_skills")
    @classmethod
    def normalize_grounded_skills(cls, value: list[str]) -> list[str]:
        return _normalize_skill_list(value)


def enforce_grounded_output(
    candidate_output: dict[str, Any] | None,
    allowed_missing_skills: list[str],
    deterministic_score: float,
) -> dict[str, Any]:
    """Validate LLM feedback against allowed missing skills and keep deterministic score intact."""
    allowed_set = set(_normalize_skill_list(allowed_missing_skills))
    raw = candidate_output or {}

    raw_skills = raw.get("grounded_missing_skills")
    if isinstance(raw_skills, list):
        filtered_skills = sorted(set(_normalize_skill_list(raw_skills)) & allowed_set)
    else:
        filtered_skills = sorted(allowed_set)

    steps = raw.get("actionable_steps", [])
    if not isinstance(steps, list):
        steps = []
    cleaned_steps = [str(s).strip() for s in steps if s and str(s).strip()][:10]

    summary = str(raw.get("summary") or "").strip()
    if not summary:
        summary = build_offline_feedback(sorted(allowed_set), deterministic_score)["summary"]

    if not cleaned_steps:
        cleaned_steps = build_offline_feedback(sorted(allowed_set), deterministic_score)["actionable_steps"]

    validated = GroundedFeedback(
        summary=summary,
        actionable_steps=cleaned_steps,
        grounded_missing_skills=filtered_skills,
    )

    return {
        "score": float(deterministic_score),
        "summary": validated.summary,
        "actionable_steps": validated.actionable_steps,
        "grounded_missing_skills": validated.grounded_missing_skills,
    }


def build_offline_feedback(missing_required: list[str], deterministic_score: float) -> dict[str, Any]:
    """Deterministic offline fallback when LLM_API_KEY is missing or unreachable."""
    missing = _normalize_skill_list(missing_required)

    if not missing:
        summary = (
            f"Deterministic match score is {deterministic_score:.1f}. "
            "All required skills are covered in the resume."
        )
        steps = ["Keep project metrics and recent production examples updated for interviews."]
    else:
        summary = (
            f"Deterministic match score is {deterministic_score:.1f}. "
            f"Focus on closing these missing required skills: {', '.join(missing)}."
        )
        steps = [
            f"Build a small hands-on project or lab demonstrating {skill} and document it in your portfolio."
            for skill in missing
        ]

    return {
        "score": float(deterministic_score),
        "summary": summary,
        "actionable_steps": steps,
        "grounded_missing_skills": missing,
    }


def run_safety_pipeline(
    resume_text: str,
    missing_required: list[str],
    deterministic_score: float,
    llm_draft_output: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute all 4 safety layers deterministically (offline-first)."""
    pii_clean_text, pii_counts = redact_pii(resume_text)
    sanitized_text, injection_flagged, injection_triggers = sanitize_prompt_injection(pii_clean_text)

    api_key = (os.getenv("LLM_API_KEY") or os.getenv("GEMINI_API_KEY") or os.getenv("GROQ_API_KEY") or "").strip()

    if llm_draft_output is not None:
        feedback = enforce_grounded_output(
            candidate_output=llm_draft_output,
            allowed_missing_skills=missing_required,
            deterministic_score=deterministic_score,
        )
        mode = "grounded_llm" if api_key else "guarded_offline_override"
    else:
        feedback = build_offline_feedback(missing_required, deterministic_score)
        mode = "offline_fallback"

    return {
        "sanitized_resume": sanitized_text,
        "score": float(deterministic_score),
        "pii_redacted": pii_counts,
        "injection_detected": injection_flagged,
        "injection_triggers": injection_triggers,
        "mode": mode,
        "feedback": feedback,
    }