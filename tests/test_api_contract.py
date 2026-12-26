from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def _load_fastapi_app():
    try:
        from src.api.main import app  # type: ignore

        return app
    except ModuleNotFoundError:
        return None


APP = _load_fastapi_app()
pytestmark = pytest.mark.skipif(
    APP is None,
    reason="src.api.main is not present on this branch; merge feat/w3-fastapi-service to run live API contract tests.",
)


def test_healthz_contract() -> None:
    client = TestClient(APP)
    res = client.get("/healthz")
    assert res.status_code == 200


def test_match_endpoint_valid_payload() -> None:
    client = TestClient(APP)
    payload = {
        "candidate_resume": "BSCS grad skilled in Python, SQL, FastAPI, Git",
        "candidate_years_exp": 1.5,
        "job_title": "Junior AI Engineer",
        "required_skills": ["python", "fastapi", "sql", "docker"],
        "preferred_skills": ["pytest", "redis"],
    }
    res = client.post("/api/v1/match", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert isinstance(body, dict)


def test_match_endpoint_422_on_missing_required_fields() -> None:
    client = TestClient(APP)
    res = client.post("/api/v1/match", json={"candidate_resume": ""})
    assert res.status_code == 422


def test_match_endpoint_422_on_invalid_years_exp() -> None:
    client = TestClient(APP)
    payload = {
        "candidate_resume": "Python dev",
        "candidate_years_exp": -5,
        "job_title": "AI Engineer",
        "required_skills": ["python"],
    }
    res = client.post("/api/v1/match", json=payload)
    assert res.status_code == 422