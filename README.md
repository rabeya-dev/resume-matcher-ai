# Resume Matcher AI — Week 1

Deterministic repository bootstrap and synthetic dataset generator for Week 1.

## 3-Step Setup & Run

1. Create and activate a virtual environment, then install dependencies:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Generate the synthetic dataset (`seed=42`):
   ```powershell
   $env:PYTHONPATH="src"
   python -m matcher.data_gen --seed 42
   ```
3. Run the test suite:
   ```powershell
   python -m pytest -q
   ```

## Sample Output Counts

- **Candidates:** 300 (`data/synthetic/candidates.jsonl`)
- **Job Postings:** 60 (`data/synthetic/jobs.jsonl`)
- **Application Outcomes:** 1,200 (`data/synthetic/outcomes.jsonl`)

feat/w1-repo-bootstrap
## Week 1 Bootstrap 
echo.>> README.md
echo ## Week 1 Bootstrap >> README.md
 main



## Benchmarks & Quality Gates (`v1.0.0`)
| Check / Metric | Target | Status | Notes |
| :--- | :---: | :---: | :--- |
| `pytest -v` Suite | 25+ passing | **29 passed, 4 skipped** | `test_api_contract.py` skipped pending `src/api/main.py` merge |
| NDCG@10 (Golden Benchmark) | `>= 0.80` | **PASS** | `tests/test_eval_gate.py` |
| Precision@5 (Golden Benchmark) | `>= 0.75` | **PASS** | `tests/test_eval_gate.py` |
| Four-Fifths Impact Ratio | `>= 0.80` | **PASS** | `tests/test_fairness_guardrails_gate.py` |
| Guardrail Latency (n=100) | Sub-ms local | **p50=0.02ms, p95=0.03ms, p99=0.06ms** | `run_safety_pipeline` |
| Monthly Cost (100k views) | Tiered + cache | **$595.00 -> $56.35/mo** | Lazy LLM + SHA-256 cache (45% hit) |

## Demo Walkthrough (3–5 Min)
- Video link:[ `<paste Unlisted YouTube / Loom / Drive URL here>`](https://drive.google.com/file/d/1rB9d5C9slzvs_z5du5-My47Mn7USQBca/view?usp=sharing)
- Covers: `pytest -v` gates, FastAPI `/docs` strong vs. low match, and live prompt-injection + CNIC PII redaction.
