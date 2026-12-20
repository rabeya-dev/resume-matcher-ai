"""Tests for deterministic synthetic dataset generation."""

from datetime import datetime, timezone

from matcher.data_gen import (
    CANDIDATE_COUNT,
    JOB_COUNT,
    OUTCOME_COUNT,
    generate_dataset,
)


def test_reproducibility_same_seed():
    run1 = generate_dataset(seed=42)
    run2 = generate_dataset(seed=42)
    assert run1 == run2


def test_different_seed_changes_output():
    run1 = generate_dataset(seed=42)
    run2 = generate_dataset(seed=99)
    assert run1 != run2


def test_record_counts():
    data = generate_dataset(seed=42)
    assert len(data["candidates"]) == CANDIDATE_COUNT == 300
    assert len(data["jobs"]) == JOB_COUNT == 60
    assert len(data["outcomes"]) == OUTCOME_COUNT == 1200


def test_schemas_and_types():
    data = generate_dataset(seed=42)
    c = data["candidates"][0]
    assert {"candidate_id", "city", "years_exp", "raw_skills", "resume_text"} <= set(c)
    assert isinstance(c["years_exp"], int)
    assert isinstance(c["raw_skills"], list)

    j = data["jobs"][0]
    assert {
        "job_id",
        "title",
        "required_skills",
        "preferred_skills",
        "created_at",
    } <= set(j)

    o = data["outcomes"][0]
    assert {"candidate_id", "job_id", "applied_at", "shortlisted"} <= set(o)
    assert o["shortlisted"] in (0, 1)


def test_foreign_key_references():
    data = generate_dataset(seed=42)
    cand_ids = {c["candidate_id"] for c in data["candidates"]}
    job_ids = {j["job_id"] for j in data["jobs"]}
    for row in data["outcomes"]:
        assert row["candidate_id"] in cand_ids
        assert row["job_id"] in job_ids


def test_six_month_timestamp_span():
    data = generate_dataset(seed=42)
    applied_dates = [
        datetime.fromisoformat(r["applied_at"]).astimezone(timezone.utc)
        for r in data["outcomes"]
    ]
    span_days = (max(applied_dates) - min(applied_dates)).days
    assert span_days >= 150


def test_messy_skills_and_fresh_grads():
    data = generate_dataset(seed=42)
    all_skills = [s for c in data["candidates"] for s in c["raw_skills"]]
    assert any(s != s.strip() or s.islower() or s.isupper() for s in all_skills)
    assert any(c["years_exp"] == 0 for c in data["candidates"])
