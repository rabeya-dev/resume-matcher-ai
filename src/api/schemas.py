from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_RESUME_BYTES = 50_000
MAX_SKILLS_COUNT = 100


class MatchRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    candidate_resume: str = Field(..., min_length=1, description="Candidate resume text (<= 50KB)")
    candidate_years_exp: float = Field(..., ge=0.0, le=50.0)
    job_title: str = Field(..., min_length=1, max_length=200)
    required_skills: list[str] = Field(default_factory=list, max_length=MAX_SKILLS_COUNT)
    preferred_skills: list[str] = Field(default_factory=list, max_length=MAX_SKILLS_COUNT)

    @field_validator("candidate_resume")
    @classmethod
    def validate_resume_size(cls, value: str) -> str:
        if len(value.encode("utf-8")) > MAX_RESUME_BYTES:
            raise ValueError("candidate_resume exceeds 50KB limit")
        return value

    @field_validator("required_skills", "preferred_skills")
    @classmethod
    def validate_skill_count(cls, value: list[str]) -> list[str]:
        if len(value) > MAX_SKILLS_COUNT:
            raise ValueError(f"Skill list exceeds {MAX_SKILLS_COUNT} items")
        return value


class MatchResponse(BaseModel):
    score: float = Field(..., ge=0.0, le=100.0)
    matched_required: list[str]
    missing_required: list[str]
    model_version: str
    latency_ms: float = Field(..., ge=0.0)
    request_id: str


class HealthResponse(BaseModel):
    status: str
    model_version: str