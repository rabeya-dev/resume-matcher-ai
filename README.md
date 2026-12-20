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
