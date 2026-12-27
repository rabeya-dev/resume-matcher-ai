# Model Card: `resume-matcher-ai` (`hybrid-v1.0`)

## 1. Model Details & Intended Use
- **Model / Version:** `hybrid-v1.0` (paired with `guardrails-v1` and SHA-256 content-hash caching)
- **Architecture Summary:**
  - **Stage 1 — Deterministic Skill & Hybrid Scoring:** Local CPU matching (TF-IDF + taxonomy/ontology normalization and deterministic skill-ratio checks; sub-millisecond `run_safety_pipeline` overhead at `p50=0.02 ms`, `p95=0.03 ms`, `p99=0.06 ms` locally).
  - **Stage 2 — 4-Layer Safety Pipeline (`src/matcher/safety/guardrails.py`):** Regex PII redaction (CNIC, phone, email), prompt-injection/Unicode stripping, Pydantic `GroundedFeedback` schema validation, and deterministic offline fallback.
  - **Stage 3 — Tiered Lazy LLM Career Tips:** Invoked only on clicked job details on cache miss (`sha256(normalized_skills|job_id|model_version)`), cutting projected monthly cost from **$595.00** (naive eager) to **$56.35** (tiered + 45% cache hit at 100k match views/mo).
- **Training & Benchmark Data Provenance:** 100% synthetic audit cohorts and Golden Benchmark fixtures (no live candidate PII or external hiring logs used in training).
- **Intended Use:** Decision-support candidate-to-role ranking and grounded skill-gap guidance to assist recruiters and applicants.
- **Explicit Out-of-Scope Uses:**
  - **Never** use for automated hiring rejection, termination, or final selection without human review.
  - **Never** use as a sole legal compliance determination under EEOC guidelines or EU AI Act high-risk obligations.
  - **Never** pass unredacted PII or raw private cover letters into shared cache keys.

## 2. Offline Performance & Fairness Summary
Verified via `pytest -v` on `feat/w5-eval-gate` (`29 passed, 4 skipped, 1 warning in 15.04s`; `tests/test_api_contract.py` skipped pending `src.api.main` merge from `feat/w3-fastapi-service`):

| Metric / Gate | Target / Threshold | Observed Status | Notes |
| :--- | :---: | :---: | :--- |
| **NDCG@10** | `>= 0.80` | **PASS** | Verified on synthetic Golden Benchmark (`tests/test_eval_gate.py`) |
| **Precision@5** | `>= 0.75` | **PASS** | Verified on synthetic Golden Benchmark (`tests/test_eval_gate.py`) |
| **Four-Fifths Impact Ratio** | `>= 0.80` (`passes_four_fifths=True`) | **PASS** | Verified on synthetic audit cohort (`tests/test_fairness_guardrails_gate.py`) |
| **Behavioral Invariance** | `delta == 0.0` | **PASS** | Name, city, whitespace, and casing swaps (`tests/test_behavioral.py`) |
| **Prompt-Injection Score Delta** | `0.0` (blocked/stripped) | **PASS** | Guardrail + numeric score isolation (`tests/test_fairness_guardrails_gate.py`) |

### Known Failure Slices
- **Sparse / Fresh-Grad Resumes:** Low skill-token density can depress overlap scores even when transferable project potential exists.
- **Niche or Unlisted Skills:** Emerging frameworks outside the taxonomy can trigger false negatives or inflated unknown-skill counts.
- **Multilingual / Non-Latin CVs & Obfuscation:** Bengali, Urdu, Arabic phrasing, homoglyphs, or unusual formatting proxies require human reviewer oversight.
- **Unmerged API Contract Gate:** Live `/healthz`, `/api/v1/match`, and 2 MB payload `422` checks remain skipped until `feat/w3-fastapi-service` is merged.

## 3. Production Drift Alerts
| Signal | Alert Threshold | Primary Response |
| :--- | :---: | :--- |
| `unknown_skill_rate` | `> 15%` | Audit incoming skill tokens, expand taxonomy mappings, and bump `model_version` after cache invalidation. |
| Score Distribution `PSI` | `> 0.20` | Freeze weight/regex promotions, inspect cohort shift & fairness ratios, and re-run Golden Benchmark. |
| `p95_latency` | `> 200 ms` | Check LLM upstream timeouts and cache hit rate; if sustained, execute the 30-second rollback in `RUNBOOK.md`. |