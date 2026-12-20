"""Deterministic synthetic dataset generator for Resume Matcher AI."""

from __future__ import annotations

import argparse
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

CANDIDATE_COUNT = 300
JOB_COUNT = 60
OUTCOME_COUNT = 1200

CITIES = [
    "Dhaka",
    "Karachi",
    "Lahore",
    "Islamabad",
    "Riyadh",
    "Dubai",
    "Chattogram",
]

SKILL_POOL = [
    "Python",
    "python ",
    "PYTHON",
    "FastAPI",
    "Django",
    "PostgreSQL",
    "Docker",
    "Node.js",
    "NodeJS",
    "node.js ",
    "PyTorch",
    "scikit-learn",
    "SQL",
    "Git",
    "REST APIs",
]

JOB_TITLES = [
    "Junior AI Engineer",
    "Backend Python Developer",
    "ML Platform Engineer",
    "Data & API Engineer",
    "Applied ML Associate",
]


def _format_skills(rng: random.Random, count: int, sparse: bool = False) -> list[str]:
    if sparse:
        return rng.sample(["Python", "SQL", "Git", "python "], k=rng.randint(1, 2))
    chosen = rng.sample(SKILL_POOL, k=min(count, len(SKILL_POOL)))
    return chosen


def generate_dataset(seed: int = 42) -> dict[str, list[dict[str, Any]]]:
    """Generate deterministic candidates, jobs, and application outcomes."""
    rng = random.Random(seed)
    base_time = datetime(2026, 12, 1, 0, 0, 0, tzinfo=timezone.utc)
    six_months_seconds = 180 * 24 * 3600

    candidates: list[dict[str, Any]] = []
    for i in range(1, CANDIDATE_COUNT + 1):
        is_fresh_grad = i % 10 == 0
        years_exp = 0 if is_fresh_grad else rng.randint(1, 6)
        raw_skills = _format_skills(rng, rng.randint(3, 7), sparse=is_fresh_grad)
        resume_text = (
            f"Candidate {i} with {years_exp} years experience. "
            f"Skills: {', '.join(s.strip() for s in raw_skills)}."
        )
        candidates.append(
            {
                "candidate_id": f"cand_{i:04d}",
                "city": rng.choice(CITIES),
                "years_exp": years_exp,
                "raw_skills": raw_skills,
                "resume_text": resume_text,
            }
        )

    jobs: list[dict[str, Any]] = []
    for j in range(1, JOB_COUNT + 1):
        created_offset = rng.randint(0, six_months_seconds)
        created_at = (base_time - timedelta(seconds=created_offset)).isoformat()
        required_skills = _format_skills(rng, rng.randint(2, 4))
        preferred_skills = _format_skills(rng, rng.randint(1, 3))
        jobs.append(
            {
                "job_id": f"job_{j:04d}",
                "title": f"{rng.choice(JOB_TITLES)} #{j}",
                "required_skills": required_skills,
                "preferred_skills": preferred_skills,
                "created_at": created_at,
            }
        )

    candidate_ids = [c["candidate_id"] for c in candidates]
    job_ids = [j["job_id"] for j in jobs]

    outcomes: list[dict[str, Any]] = []
    for k in range(1, OUTCOME_COUNT + 1):
        applied_offset = rng.randint(0, six_months_seconds)
        applied_at = (base_time - timedelta(seconds=applied_offset)).isoformat()
        outcomes.append(
            {
                "candidate_id": rng.choice(candidate_ids),
                "job_id": rng.choice(job_ids),
                "applied_at": applied_at,
                "shortlisted": 1 if rng.random() < 0.25 else 0,
            }
        )

    return {
        "candidates": candidates,
        "jobs": jobs,
        "outcomes": outcomes,
    }


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def save_dataset(output_dir: Path, seed: int = 42) -> dict[str, Path]:
    """Generate and persist synthetic JSONL files."""
    dataset = generate_dataset(seed=seed)
    paths = {
        "candidates": output_dir / "candidates.jsonl",
        "jobs": output_dir / "jobs.jsonl",
        "outcomes": output_dir / "outcomes.jsonl",
    }
    _write_jsonl(paths["candidates"], dataset["candidates"])
    _write_jsonl(paths["jobs"], dataset["jobs"])
    _write_jsonl(paths["outcomes"], dataset["outcomes"])
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic dataset.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=Path("data/synthetic"))
    args = parser.parse_args()
    save_dataset(args.out, seed=args.seed)


if __name__ == "__main__":
    main()
