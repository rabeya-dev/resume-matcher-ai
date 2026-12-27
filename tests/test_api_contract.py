from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.api.main import app as APP

try:
    from src.matcher.hybrid_matcher import HybridMatcher
except ImportError:  # pragma: no cover
    HybridMatcher = None  # type: ignore[assignment]


def _ensure_matcher(client: TestClient) -> None:
    """Ensure app.state.matcher exists even if lifespan did not populate it."""
    if getattr(client.app.state, "matcher", None) is None and HybridMatcher is not None:
        client.app.state.matcher = HybridMatcher()


def test_healthz_contract() -> None:
    with TestClient(APP) as client:
        res = client.get("/healthz")
        assert res.status_code == 200


def test_match_endpoint_valid_payload() -> None:
    payload = {
        "candidate_resume": "BSCS grad skilled in Python, SQL, FastAPI, Git",
        "candidate_years_exp": 1.5,
        "job_title": "Junior AI Engineer",
        "required_skills": ["python", "fastapi", "sql", "docker"],
        "preferred_skills": ["pytest", "redis"],
    }
    with TestClient(APP) as client:
        _ensure_matcher(client)
        res = client.post("/api/v1/match", json=payload)

    assert res.status_code == 200
    body = res.json()
    assert isinstance(body, dict)


def test_match_endpoint_422_on_missing_required_fields() -> None:
    payload = {
        "candidate_resume": "Python developer",
    }
    with TestClient(APP) as client:
        res = client.post("/api/v1/match", json=payload)

    assert res.status_code == 422


def test_match_endpoint_422_on_invalid_years_exp() -> None:
    payload = {
        "candidate_resume": "BSCS grad skilled in Python, SQL, FastAPI, Git",
        "candidate_years_exp": -5,
        "job_title": "Junior AI Engineer",
        "required_skills": ["python", "fastapi", "sql", "docker"],
    }
    with TestClient(APP) as client:
        res = client.post("/api/v1/match", json=payload)

    assert res.status_code == 422