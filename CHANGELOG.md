# Changelog

All notable changes to `resume-matcher-ai` are documented in this file.

## [v1.0.0] - 2026-12-28
### Added
- **4-Layer Safety Guardrails (`src/matcher/safety/guardrails.py`):** Regex PII redaction (CNIC, phone, email), prompt-injection and zero-width Unicode stripping, Pydantic `GroundedFeedback` validation, and deterministic offline fallback (`p50=0.02 ms`, `p95=0.03 ms`, `p99=0.06 ms` locally).
- **Pytest Quality Gates (`tests/`):** Added `test_eval_gate.py` (DCG@K, NDCG@10 >= 0.80, Precision@5 >= 0.75), `test_behavioral.py` (monotonicity and invariance with `delta == 0.0`), `test_fairness_guardrails_gate.py` (four-fifths audit and injection score isolation), and `test_api_contract.py`.
- **Red-Team Resolution Log:** Documented 8 adversarial probes (keyword stuffing, prompt injection, PII exfiltration, payload DoS, substring false positives, demographic proxy swaps, empty/non-English CVs, LLM fallback) plus human-review residual risks.
- **Governance & Operations:** Added `MODEL_CARD.md` (`hybrid-v1.0`, drift alerts at `unknown_skill_rate > 15%`, `PSI > 0.20`, `p95_latency > 200 ms`) and `RUNBOOK.md` (30-second rollback via `MATCHER_MODE=deterministic_only`).

### Notes
- `tests/test_api_contract.py` remains skipped until `src/api/main.py` from `feat/w3-fastapi-service` is merged into `main`.