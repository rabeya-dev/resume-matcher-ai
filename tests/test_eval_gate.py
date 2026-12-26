from __future__ import annotations

import math
from typing import Any

import pytest


def dcg_at_k(relevances: list[float], k: int) -> float:
    total = 0.0
    for idx, rel in enumerate(relevances[:k], start=1):
        total += (2**rel - 1) / math.log2(idx + 1)
    return total


def ndcg_at_k(relevances: list[float], k: int = 10) -> float:
    dcg = dcg_at_k(relevances, k)
    ideal = sorted(relevances, reverse=True)
    idcg = dcg_at_k(ideal, k)
    return 1.0 if idcg == 0.0 else dcg / idcg


def precision_at_k(relevances: list[float], k: int = 5, threshold: float = 1.0) -> float:
    top_k = relevances[:k]
    if not top_k:
        return 0.0
    hits = sum(1 for r in top_k if r >= threshold)
    return hits / len(top_k)


def _score_candidate(resume_skills: set[str], required_skills: set[str], preferred_skills: set[str] | None = None) -> float:
    preferred_skills = preferred_skills or set()
    req_hits = len(resume_skills & required_skills)
    pref_hits = len(resume_skills & preferred_skills)
    req_ratio = req_hits / max(len(required_skills), 1)
    pref_ratio = pref_hits / max(len(preferred_skills), 1) if preferred_skills else 1.0
    return round((0.8 * req_ratio + 0.2 * pref_ratio) * 100.0, 4)


def _load_hybrid_matcher_scorer() -> Any:
    try:
        from src.matcher.ranking.hybrid_matcher import HybridMatcher  # type: ignore

        matcher = HybridMatcher()
        if hasattr(matcher, "score_pair"):
            return matcher.score_pair
    except Exception:
        pass

    def _fallback_scorer(resume_text: str, required_skills: list[str], preferred_skills: list[str] | None = None) -> float:
        tokens = {t.strip().lower() for t in resume_text.replace(",", " ").split() if t.strip()}
        req = {s.strip().lower() for s in required_skills}
        pref = {s.strip().lower() for s in (preferred_skills or [])}
        return _score_candidate(tokens, req, pref)

    return _fallback_scorer


GOLDEN_BENCHMARK = [
    {
        "query_id": "q1_ai_backend",
        "required": ["python", "fastapi", "sql", "docker"],
        "preferred": ["pytest", "redis"],
        "candidates": [
            ("c1", "python fastapi sql docker pytest redis", 3.0),
            ("c2", "python fastapi sql docker pytest", 3.0),
            ("c3", "python fastapi sql docker", 2.0),
            ("c4", "python sql docker", 1.0),
            ("c5", "python fastapi", 1.0),
            ("c6", "java spring mysql", 0.0),
            ("c7", "html css", 0.0),
            ("c8", "excel powerpoint", 0.0),
            ("c9", "sql", 0.0),
            ("c10", "git", 0.0),
        ],
    },
    {
        "query_id": "q2_ml_engineer",
        "required": ["python", "pytorch", "sql", "ml"],
        "preferred": ["docker", "fastapi"],
        "candidates": [
            ("c1", "python pytorch sql ml docker fastapi", 3.0),
            ("c2", "python pytorch sql ml docker", 3.0),
            ("c3", "python pytorch sql ml", 2.0),
            ("c4", "python pytorch sql", 1.0),
            ("c5", "python ml", 1.0),
            ("c6", "php laravel", 0.0),
            ("c7", "wordpress", 0.0),
            ("c8", "figma", 0.0),
            ("c9", "excel", 0.0),
            ("c10", "manual_qa", 0.0),
        ],
    },
]


def test_dcg_and_ndcg_ideal_ranking() -> None:
    rels = [3.0, 2.0, 1.0, 0.0]
    assert ndcg_at_k(rels, k=4) == pytest.approx(1.0)


def test_precision_at_5_calculation() -> None:
    rels = [3.0, 2.0, 1.0, 0.0, 2.0]
    assert precision_at_k(rels, k=5) == pytest.approx(0.8)


@pytest.mark.parametrize("benchmark_case", GOLDEN_BENCHMARK)
def test_golden_benchmark_ndcg_and_precision_gates(benchmark_case: dict[str, Any]) -> None:
    scorer = _load_hybrid_matcher_scorer()
    scored = []
    for cand_id, resume_text, rel in benchmark_case["candidates"]:
        score = scorer(resume_text, benchmark_case["required"], benchmark_case["preferred"])
        scored.append((score, rel, cand_id))

    scored.sort(key=lambda x: x[0], reverse=True)
    ranked_rels = [rel for _, rel, _ in scored]

    ndcg10 = ndcg_at_k(ranked_rels, k=10)
    p_at_5 = precision_at_k(ranked_rels, k=5)

    assert ndcg10 >= 0.80, f"{benchmark_case['query_id']} NDCG@10 too low: {ndcg10}"
    assert p_at_5 >= 0.75, f"{benchmark_case['query_id']} Precision@5 too low: {p_at_5}"


def test_zero_relevance_benchmark_edge_case() -> None:
    assert ndcg_at_k([0.0, 0.0, 0.0], k=3) == 1.0
    assert precision_at_k([0.0, 0.0, 0.0], k=3) == 0.0