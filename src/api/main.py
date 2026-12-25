from __future__ import annotations

import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request

from src.api.schemas import HealthResponse, MatchRequest, MatchResponse
from src.matcher.ranking.hybrid_matcher import HybridMatcher

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config" / "ranking_weights.json"
TAXONOMY_PATH = ROOT / "data" / "taxonomy.json"
MODEL_VERSION = "hybrid-v1.0"


def _years_to_level(years: float) -> str:
    if years < 1.0:
        return "entry"
    if years < 3.0:
        return "junior"
    if years < 6.0:
        return "mid"
    return "senior"


def _load_normalizer() -> Any:
    try:
        from src.matcher.taxonomy.normalizer import SkillNormalizer

        if TAXONOMY_PATH.exists():
            return SkillNormalizer(TAXONOMY_PATH)
    except Exception:
        pass

    try:
        from src.matcher.taxonomy.normalizer import extract_skills

        return extract_skills
    except Exception:
        return None


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.matcher = HybridMatcher.from_config_file(CONFIG_PATH)
    app.state.normalizer = _load_normalizer()
    app.state.model_version = MODEL_VERSION
    yield


app = FastAPI(
    title="Resume Matcher AI Service",
    version=MODEL_VERSION,
    lifespan=lifespan,
)


@app.get("/healthz", response_model=HealthResponse)
def healthz(request: Request) -> HealthResponse:
    version = getattr(request.app.state, "model_version", MODEL_VERSION)
    return HealthResponse(status="ok", model_version=version)


@app.post("/api/v1/match", response_model=MatchResponse)
def match_resume(payload: MatchRequest, request: Request) -> MatchResponse:
    start = time.perf_counter()
    matcher: HybridMatcher = request.app.state.matcher

    result = matcher.score_candidate(
        job_text=payload.job_title,
        resume_text=payload.candidate_resume,
        required_skills=payload.required_skills,
        preferred_skills=payload.preferred_skills,
        job_level="junior",
        candidate_level=_years_to_level(payload.candidate_years_exp),
    )

    latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
    request_id = f"req_{uuid.uuid4().hex[:6]}"

    return MatchResponse(
        score=round(float(result["score"]), 1),
        matched_required=list(result["matched_required_skills"]),
        missing_required=list(result["missing_required_skills"]),
        model_version=getattr(request.app.state, "model_version", MODEL_VERSION),
        latency_ms=latency_ms,
        request_id=request_id,
    )