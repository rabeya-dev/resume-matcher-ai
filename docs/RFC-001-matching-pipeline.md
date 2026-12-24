# RFC-001: Smart Resume-to-Job Matching Pipeline & Skill Taxonomy

- **Author:** Rabeya Akter (`rabeya-dev`)
- **Status:** Proposed (Week 1 • Task 2)
- **Scale Target:** 50,000 candidates × 5,000 active jobs
- **Target SLO:** End-to-end p95 latency **< 150ms** (zero paid API keys required)

## 1. Two-Stage Architecture Flow

To match 50,000 candidates against 5,000 active jobs fast and cheaply on standard CPU hardware, we split matching into two stages:

- **Stage 1 — Fast Recall (< 25ms):** Uses a skill inverted index plus lightweight TF-IDF / vector similarity to narrow 5,000 active jobs down to the **top-100 candidate jobs**.
- **Stage 2 — Explainable Re-Ranker (< 125ms):** Scores only those top-100 jobs on a **0–100 scale**, computes matched vs. missing skills, builds a score breakdown, and generates an upskilling tip.

Flow:
`Resume -> Skill Normalizer -> Stage 1 Recall (<25ms, Top-100 Jobs) -> Stage 2 Re-Ranker (<125ms, 0-100 Score) -> FastAPI JSON Response`

## 2. Canonical Skill Taxonomy Design

Raw resumes and job posts have messy text, so every skill is lowercased, trimmed, stripped of punctuation, and mapped to a canonical ID:

| Raw / Variant Skills | Canonical Skill |
| :--- | :--- |
| `Vue3`, `Vue.js`, `vue js` | `vue` |
| `scikit-learn`, `sklearn` | `scikit-learn` |
| `Postgres`, `PostgreSQL`, `psql` | `postgresql` |
| `Node.js`, `NodeJS`, `node` | `nodejs` |
| `JS`, `JavaScript`, `ECMAScript` | `javascript` |
| `Python `, `python3`, `PY` | `python` |
| `DRF`, `Django REST Framework` | `django-rest-framework` |
| `Fast API`, `fastapi` | `fastapi` |
| `K8s`, `Kubernetes` | `kubernetes` |
| `PyTorch`, `torch` | `pytorch` |

**Mandatory vs. Preferred separation:**
- `required_skills` (mandatory): Core skills needed for the job; carries higher weight (e.g., 70% of skill score) and directly populates `missing_required`.
- `preferred_skills` (nice-to-have): Bonus skills that add extra credit (e.g., 30% of skill score) without disqualifying fresh graduates.

## 3. Explainable API JSON Contract

```json
{
  "candidate_id": "cand_00042",
  "job_id": "job_00015",
  "score": 82,
  "model_version": "hybrid-tfidf-rules-v1.0.0",
  "latency_ms": 96,
  "fallback_active": false,
  "matched_required": ["python", "fastapi", "postgresql"],
  "missing_required": ["docker"],
  "matched_preferred": ["scikit-learn"],
  "score_breakdown": {
    "required_skills_score": 52.5,
    "preferred_skills_score": 15.0,
    "experience_alignment_score": 14.5,
    "weights": {
      "required_skills": 0.70,
      "preferred_skills": 0.15,
      "experience_alignment": 0.15
    }
  },
  "upskilling_tip": "Add a small Dockerized project to cover your missing required skill: docker."
}
```

## 4. Anti-Leakage Split, Fairness & Fallback Policy

- **Chronological split:** Split historical outcomes by time (for example, **Jan–Apr train**, **May validation**, **Jun test**) instead of random splitting. Random splits leak future hiring patterns and duplicate job/candidate context into training, producing fake high accuracy.
- **Excluded proxy / protected features:** Do **not** use `city` stereotypes, `gender`, `age`, or `university_name` inside the match score so candidates are judged on skills and role fit rather than proxies.
- **Fallback policy:** If the embedding or ML model fails to load, the API switches automatically to a deterministic rule-based matcher (skill overlap + weighted score), sets `"fallback_active": true` and `"model_version": "rule-fallback-v1.0.0"`, and still returns a valid response under the latency budget.