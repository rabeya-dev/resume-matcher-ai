from __future__ import annotations

import math
from pathlib import Path

from src.matcher.ranking.hybrid_matcher import HybridMatcher, _extract_resume_skills

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "ranking_weights.json"

BENCHMARK_QUERIES = [
    {
        "query_id": "q1_backend",
        "role_family": "Backend",
        "job_text": "Junior Python FastAPI backend engineer with SQL and pytest REST APIs",
        "required_skills": ["python", "fastapi", "sql"],
        "preferred_skills": ["docker", "pytest"],
        "job_level": "junior",
        "candidates": [
            ("c1", "Python FastAPI SQL Docker pytest REST API developer", "junior", False, 3),
            ("c2", "Python Django Flask SQL REST API developer", "junior", True, 2),
            ("c3", "Python pandas numpy data analysis notebooks", "entry", False, 1),
            ("c4", "Java Spring Boot Oracle enterprise backend engineer", "senior", False, 0),
            ("c5", "Frontend React TypeScript CSS UI developer", "junior", False, 0),
        ],
    },
    {
        "query_id": "q2_ml",
        "role_family": "AI/ML",
        "job_text": "Junior ML engineer with Python scikit-learn PyTorch model serving",
        "required_skills": ["python", "scikit-learn", "pytorch"],
        "preferred_skills": ["docker", "fastapi"],
        "job_level": "junior",
        "candidates": [
            ("c1", "Python scikit-learn PyTorch FastAPI Docker ML engineer", "junior", False, 3),
            ("c2", "Python tensorflow keras scikit-learn ML practitioner", "junior", True, 2),
            ("c3", "Python SQL ETL dashboard analyst", "entry", False, 1),
            ("c4", "PHP Laravel WordPress CMS developer", "mid", False, 0),
            ("c5", "Manual QA Selenium test cases", "junior", False, 0),
        ],
    },
    {
        "query_id": "q3_frontend",
        "role_family": "Frontend",
        "job_text": "Frontend engineer with React TypeScript testing and responsive UI",
        "required_skills": ["react", "typescript"],
        "preferred_skills": ["nodejs", "docker"],
        "job_level": "junior",
        "candidates": [
            ("c1", "React TypeScript Node.js Docker frontend engineer", "junior", False, 3),
            ("c2", "Vue TypeScript React UI engineer", "junior", True, 2),
            ("c3", "HTML CSS bootstrap static pages", "entry", False, 1),
            ("c4", "C++ embedded firmware engineer", "senior", False, 0),
            ("c5", "PostgreSQL DBA backup scripts", "mid", False, 0),
        ],
    },
    {
        "query_id": "q4_data",
        "role_family": "Data",
        "job_text": "Data engineer with SQL Python ETL pipelines and warehouse modeling",
        "required_skills": ["sql", "python"],
        "preferred_skills": ["docker", "airflow"],
        "job_level": "junior",
        "candidates": [
            ("c1", "SQL Python Docker Airflow ETL data engineer", "junior", False, 3),
            ("c2", "SQL Python pandas warehouse queries", "junior", True, 2),
            ("c3", "Excel pivot tables reporting analyst", "entry", False, 1),
            ("c4", "iOS SwiftUI mobile app developer", "senior", False, 0),
            ("c5", "Figma UI designer wireframes", "junior", False, 0),
        ],
    },
]


def precision_at_k(rels: list[int], k: int = 5) -> float:
    top = rels[:k]
    if not top:
        return 0.0
    return sum(1 for r in top if r >= 2) / len(top)


def ndcg_at_k(rels: list[int], k: int = 10) -> float:
    top = rels[:k]
    dcg = sum((2**r - 1) / math.log2(idx + 2) for idx, r in enumerate(top))
    ideal = sorted(rels, reverse=True)[:k]
    idcg = sum((2**r - 1) / math.log2(idx + 2) for idx, r in enumerate(ideal))
    return (dcg / idcg) if idcg > 0 else 0.0


def baseline_score(required_skills: list[str], resume_text: str) -> float:
    req = {s.lower() for s in required_skills}
    found = _extract_resume_skills(resume_text)
    return len(req & found) / len(req) if req else 0.0


def main() -> None:
    matcher = HybridMatcher.from_config_file(CONFIG_PATH)

    base_p5, base_ndcg = [], []
    hyb_p5, hyb_ndcg = [], []

    for q in BENCHMARK_QUERIES:
        req = q["required_skills"]
        base_ranked = sorted(
            q["candidates"],
            key=lambda item: baseline_score(req, item[1]),
            reverse=True,
        )
        hyb_ranked = sorted(
            q["candidates"],
            key=lambda item: matcher.score_candidate(
                job_text=q["job_text"],
                resume_text=item[1],
                required_skills=req,
                preferred_skills=q["preferred_skills"],
                job_level=q["job_level"],
                candidate_level=item[2],
                adjacent_stack=item[3],
            )["score"],
            reverse=True,
        )

        base_rels = [item[4] for item in base_ranked]
        hyb_rels = [item[4] for item in hyb_ranked]

        base_p5.append(precision_at_k(base_rels, 5))
        base_ndcg.append(ndcg_at_k(base_rels, 10))
        hyb_p5.append(precision_at_k(hyb_rels, 5))
        hyb_ndcg.append(ndcg_at_k(hyb_rels, 10))

    avg_base_p5 = sum(base_p5) / len(base_p5)
    avg_hyb_p5 = sum(hyb_p5) / len(hyb_p5)
    avg_base_ndcg = sum(base_ndcg) / len(base_ndcg)
    avg_hyb_ndcg = sum(hyb_ndcg) / len(hyb_ndcg)

    print("| Model | Precision@5 | NDCG@10 |")
    print("| :--- | :---: | :---: |")
    print(f"| Baseline (Keyword Overlap) | {avg_base_p5:.4f} | {avg_base_ndcg:.4f} |")
    print(f"| Hybrid Matcher | {avg_hyb_p5:.4f} | {avg_hyb_ndcg:.4f} |")


if __name__ == "__main__":
    main()