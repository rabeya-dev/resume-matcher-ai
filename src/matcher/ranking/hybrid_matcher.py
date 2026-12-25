from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

try:
    from src.matcher.taxonomy.normalizer import extract_skills
except Exception:  # pragma: no cover - fallback if taxonomy package isn't on path
    extract_skills = None  # type: ignore[assignment]

_TOKEN_RE = re.compile(r"[a-z0-9+#.]+")


@dataclass(frozen=True)
class RankingConfig:
    mandatory_weight: float
    preferred_weight: float
    text_similarity_weight: float
    experience_weight: float
    min_mandatory_coverage: float
    max_score_when_below_threshold: float
    experience_scores: dict[str, float]
    ngram_range: tuple[int, int]
    sublinear_tf: bool


def load_ranking_config(config_path: str | Path) -> RankingConfig:
    path = Path(config_path)
    data = json.loads(path.read_text(encoding="utf-8"))

    weights = data["weights"]
    guardrail = data["guardrail"]
    exp_scores = data.get("experience_scores", {})
    tfidf_cfg = data.get("tfidf", {})

    total_weight = (
        float(weights["mandatory_skill"])
        + float(weights["preferred_skill"])
        + float(weights["text_similarity"])
        + float(weights["experience_alignment"])
    )
    if abs(total_weight - 1.0) > 1e-6:
        raise ValueError(f"Ranking weights must sum to 1.0, got {total_weight:.6f}")

    ngram_raw = tfidf_cfg.get("ngram_range", [1, 2])
    return RankingConfig(
        mandatory_weight=float(weights["mandatory_skill"]),
        preferred_weight=float(weights["preferred_skill"]),
        text_similarity_weight=float(weights["text_similarity"]),
        experience_weight=float(weights["experience_alignment"]),
        min_mandatory_coverage=float(guardrail["min_mandatory_coverage"]),
        max_score_when_below_threshold=float(guardrail["max_score_when_below_threshold"]),
        experience_scores={
            "exact_match": float(exp_scores.get("exact_match", 1.0)),
            "adjacent_match": float(exp_scores.get("adjacent_match", 0.7)),
            "junior_to_mid_gap": float(exp_scores.get("junior_to_mid_gap", 0.5)),
            "mismatch": float(exp_scores.get("mismatch", 0.2)),
        },
        ngram_range=(int(ngram_raw[0]), int(ngram_raw[1])),
        sublinear_tf=bool(tfidf_cfg.get("sublinear_tf", True)),
    )


def _normalize_skill_list(skills: list[str]) -> list[str]:
    cleaned = {s.strip().lower() for s in skills if s and s.strip()}
    return sorted(cleaned)


def _extract_resume_skills(resume_text: str) -> set[str]:
    if not resume_text or not resume_text.strip():
        return set()
    if extract_skills is not None:
        try:
            result = extract_skills(resume_text)
            found = {s.strip().lower() for s in result.get("canonical_skills", [])}
            if found:
                return found
        except Exception:
            pass
    return set(_TOKEN_RE.findall(resume_text.lower()))


class HybridMatcher:
    def __init__(self, config: RankingConfig) -> None:
        self.config = config
        self._vectorizer = TfidfVectorizer(
            ngram_range=config.ngram_range,
            sublinear_tf=config.sublinear_tf,
        )

    @classmethod
    def from_config_file(cls, config_path: str | Path) -> "HybridMatcher":
        return cls(load_ranking_config(config_path))

    def _compute_text_similarity(self, job_text: str, resume_text: str) -> float:
        if not job_text.strip() or not resume_text.strip():
            return 0.0
        matrix = self._vectorizer.fit_transform([job_text, resume_text])
        sim = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
        return max(0.0, min(1.0, sim))

    def _compute_experience_alignment(
        self,
        job_level: str,
        candidate_level: str,
        adjacent_stack: bool = False,
    ) -> float:
        job_lvl = (job_level or "").strip().lower()
        cand_lvl = (candidate_level or "").strip().lower()
        scores = self.config.experience_scores

        if job_lvl and job_lvl == cand_lvl:
            return scores["exact_match"]
        if adjacent_stack:
            return scores["adjacent_match"]
        if job_lvl in {"mid", "senior"} and cand_lvl in {"junior", "entry", "intern"}:
            return scores["junior_to_mid_gap"]
        return scores["mismatch"]

    def score_candidate(
        self,
        job_text: str,
        resume_text: str,
        required_skills: list[str],
        preferred_skills: list[str] | None = None,
        job_level: str = "junior",
        candidate_level: str = "junior",
        adjacent_stack: bool = False,
    ) -> dict[str, Any]:
        req_skills = _normalize_skill_list(required_skills)
        pref_skills = _normalize_skill_list(preferred_skills or [])
        resume_skills = _extract_resume_skills(resume_text)

        matched_req = sorted(s for s in req_skills if s in resume_skills)
        missing_req = sorted(s for s in req_skills if s not in resume_skills)
        matched_pref = sorted(s for s in pref_skills if s in resume_skills)

        is_empty_resume = not resume_text or not resume_text.strip()

        if is_empty_resume:
            mandatory_coverage = 0.0
            preferred_coverage = 0.0
            text_similarity = 0.0
            experience_alignment = 0.0
        else:
            mandatory_coverage = (len(matched_req) / len(req_skills)) if req_skills else 1.0
            preferred_coverage = (len(matched_pref) / len(pref_skills)) if pref_skills else 1.0
            text_similarity = self._compute_text_similarity(job_text, resume_text)
            experience_alignment = self._compute_experience_alignment(
                job_level=job_level,
                candidate_level=candidate_level,
                adjacent_stack=adjacent_stack,
            )

        cfg = self.config
        raw_score = (
            cfg.mandatory_weight * mandatory_coverage
            + cfg.preferred_weight * preferred_coverage
            + cfg.text_similarity_weight * text_similarity
            + cfg.experience_weight * experience_alignment
        ) * 100.0

        guardrail_applied = False
        final_score = raw_score
        if mandatory_coverage < cfg.min_mandatory_coverage:
            final_score = min(final_score, cfg.max_score_when_below_threshold)
            guardrail_applied = True

        final_score = round(max(0.0, min(100.0, final_score)), 4)

        return {
            "score": final_score,
            "raw_score": round(raw_score, 4),
            "guardrail_applied": guardrail_applied,
            "matched_required_skills": matched_req,
            "missing_required_skills": missing_req,
            "matched_preferred_skills": matched_pref,
            "breakdown": {
                "mandatory_skill_coverage": round(mandatory_coverage, 4),
                "preferred_skill_coverage": round(preferred_coverage, 4),
                "text_similarity_cosine": round(text_similarity, 4),
                "experience_alignment": round(experience_alignment, 4),
            },
        }