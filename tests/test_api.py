from fastapi.testclient import TestClient

from src.api.main import app


def test_healthz_returns_ok() -> None:
    with TestClient(app) as client:
        res = client.get("/healthz")
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "ok"
        assert body["model_version"] == "hybrid-v1.0"


def test_match_valid_payload() -> None:
    payload = {
        "candidate_resume": "BSCS grad skilled in Python, SQL, FastAPI, Git, Docker",
        "candidate_years_exp": 1.5,
        "job_title": "Junior AI Engineer",
        "required_skills": ["python", "fastapi", "sql", "docker"],
        "preferred_skills": ["pytest", "redis"],
    }
    with TestClient(app) as client:
        res = client.post("/api/v1/match", json=payload)
        assert res.status_code == 200
        body = res.json()
        assert 0.0 <= body["score"] <= 100.0
        assert body["model_version"] == "hybrid-v1.0"
        assert body["latency_ms"] >= 0.0
        assert body["request_id"].startswith("req_")
        assert "python" in body["matched_required"]


def test_match_rejects_too_many_skills_with_422() -> None:
    payload = {
        "candidate_resume": "Python developer",
        "candidate_years_exp": 1.0,
        "job_title": "Backend Engineer",
        "required_skills": [f"skill_{i}" for i in range(101)],
        "preferred_skills": [],
    }
    with TestClient(app) as client:
        res = client.post("/api/v1/match", json=payload)
        assert res.status_code == 422


def test_match_rejects_oversized_resume_with_422() -> None:
    payload = {
        "candidate_resume": "a" * 50_001,
        "candidate_years_exp": 1.0,
        "job_title": "Backend Engineer",
        "required_skills": ["python"],
        "preferred_skills": [],
    }
    with TestClient(app) as client:
        res = client.post("/api/v1/match", json=payload)
        assert res.status_code == 422


def test_match_rejects_invalid_types_with_422() -> None:
    payload = {
        "candidate_resume": "",
        "candidate_years_exp": -2,
        "job_title": "Backend Engineer",
        "required_skills": ["python"],
    }
    with TestClient(app) as client:
        res = client.post("/api/v1/match", json=payload)
        assert res.status_code == 422