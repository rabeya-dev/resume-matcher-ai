from pathlib import Path

import pytest

from src.matcher.ranking.hybrid_matcher import HybridMatcher, load_ranking_config

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "ranking_weights.json"


def test_load_ranking_config_weights_sum_to_one() -> None:
    cfg = load_ranking_config(CONFIG_PATH)
    total = (
        cfg.mandatory_weight
        + cfg.preferred_weight
        + cfg.text_similarity_weight
        + cfg.experience_weight
    )
    assert total == pytest.approx(1.0)
    assert cfg.min_mandatory_coverage == pytest.approx(0.50)
    assert cfg.max_score_when_below_threshold == pytest.approx(55.0)


def test_guardrail_caps_score_when_mandatory_coverage_below_threshold() -> None:
    matcher = HybridMatcher.from_config_file(CONFIG_PATH)
    result = matcher.score_candidate(
        job_text="Python FastAPI SQL backend developer",
        resume_text="Python developer with Docker and pytest",
        required_skills=["python", "fastapi", "sql"],
        preferred_skills=["docker", "pytest"],
        job_level="junior",
        candidate_level="junior",
    )
    assert result["breakdown"]["mandatory_skill_coverage"] < 0.50
    assert result["guardrail_applied"] is True
    assert result["score"] <= 55.0
    assert "fastapi" in result["missing_required_skills"]
    assert "python" in result["matched_required_skills"]


def test_score_bounds_and_breakdown_deterministic() -> None:
    matcher = HybridMatcher.from_config_file(CONFIG_PATH)
    r1 = matcher.score_candidate(
        job_text="Python FastAPI SQL REST API",
        resume_text="Python FastAPI SQL Docker pytest REST API",
        required_skills=["python", "fastapi", "sql"],
        preferred_skills=["docker", "pytest"],
        job_level="junior",
        candidate_level="junior",
    )
    r2 = matcher.score_candidate(
        job_text="Python FastAPI SQL REST API",
        resume_text="Python FastAPI SQL Docker pytest REST API",
        required_skills=["python", "fastapi", "sql"],
        preferred_skills=["docker", "pytest"],
        job_level="junior",
        candidate_level="junior",
    )
    assert r1 == r2
    assert 0.0 <= r1["score"] <= 100.0
    for val in r1["breakdown"].values():
        assert 0.0 <= val <= 1.0


def test_empty_resume_returns_zero_score_within_bounds() -> None:
    matcher = HybridMatcher.from_config_file(CONFIG_PATH)
    result = matcher.score_candidate(
        job_text="Python FastAPI SQL",
        resume_text="",
        required_skills=["python", "fastapi"],
        preferred_skills=["sql"],
    )
    assert result["score"] == 0.0
    assert result["guardrail_applied"] is True