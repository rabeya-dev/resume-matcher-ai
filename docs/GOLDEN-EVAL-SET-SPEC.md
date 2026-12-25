# Golden Evaluation Set Specification (v1.0)
**Week 2 • Task 3 — Resume Matcher AI**

## 1. Objective
Establish a frozen, human-labeled Golden Evaluation Set with graded relevance scores (`0–3`) so that Week 3+ hybrid rankers (BM25 + embeddings + skill overlap) can be benchmarked fairly against a basic keyword-search baseline using ranking metrics such as `NDCG@10`, `MRR`, and `Recall@K`.

---

## 2. 4-Tier Graded Relevance Rubric (0–3)

To maintain **≥ 85% inter-annotator agreement (IAA)** (target Cohen's κ ≥ 0.75) across two independent reviewers, every `(job_description, candidate_resume)` pair is labeled strictly on **must-have core stack alignment**, **role function fit**, and **evidence of applied work**.

| Label | Tier Name | Strict Boundary Rule | Example (Target: Junior Python / FastAPI Role) |
| :--- | :--- | :--- | :--- |
| **3** | **Ideal Shortlist** | Matches **≥ 80% of must-have skills** in the exact target stack, plus hands-on evidence (deployed project, API, production repo, or internship) matching the role function. | Has Python, FastAPI, SQL/PostgreSQL, Pytest + deployed REST API project. |
| **2** | **Strong Match** | Matches the **core language/paradigm** and **50–79% of must-haves**, or uses a directly transferable framework in the same ecosystem (low ramp-up time). | Has Python, SQL, and Django/Flask REST API experience (missing FastAPI specifically). |
| **1** | **Adjacent / Stretch** | Same broad language or domain, but **missing primary role framework/function** (significant ramp-up needed), or very sparse evidence of core delivery. | Has Python data analysis (Pandas/NumPy) and notebooks, but zero backend/API work. |
| **0** | **Hard Negative / Mismatch** | **Wrong core stack or wrong role function**, even if job title, seniority, or soft skills overlap. Keyword buzzwords alone never justify a score > 0. | "Backend Engineer" title, but stack is Java Spring Boot + Oracle (zero Python/FastAPI). |

### Disagreement Tie-Breaking Rules (for ≥ 85% Agreement)
- **Title vs. Stack:** Always score by **skills and demonstrated work**, never by job title alone.
- **Missing Evidence:** If a skill is listed only in a keyword dump without project/work context, cap the score at **2** (never **3**).
- **Adjacent Boundary (1 vs. 2):** If the candidate must learn a completely new primary paradigm (e.g., Data Analysis → Backend APIs), label **1**. If only swapping frameworks within the same paradigm (e.g., Django → FastAPI), label **2**.
- **Escalation:** Any pair where two reviewers differ by **≥ 2 points** (e.g., `0` vs `2` or `1` vs `3`) goes to a quick adjudication review to reach a single consensus label.

---

## 3. Dataset Composition & Hard Negatives

The Golden Evaluation Set (`v1.0`) consists of **120 synthetic `(job, resume)` pairs** spanning **4 role families** (30 pairs per role family), balanced across relevance tiers and candidate profiles.

### 3.1 Distribution by Role Family (Total: 120 Pairs)

| Role Family | Total Pairs | Ideal (`3`) | Strong (`2`) | Adjacent (`1`) | Hard Negative (`0`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **AI / ML Engineer** | 30 | 6 | 9 | 7 | 8 |
| **Backend Engineer** | 30 | 6 | 9 | 7 | 8 |
| **Frontend Engineer** | 30 | 6 | 9 | 7 | 8 |
| **Data Engineer / Analyst** | 30 | 6 | 9 | 7 | 8 |
| **Total** | **120** | **24 (20%)** | **36 (30%)** | **28 (23.3%)** | **32 (26.7%)** |

### 3.2 Hard Negative Strategy (≥ 20% Requirement — Actual: 26.7%)
Every role family includes **8 hard negatives** designed to punish naive keyword matching:
- **Same Title, Wrong Stack:** e.g., *Backend Engineer* (Java/Spring Boot/Oracle) paired with a *Python/FastAPI* role; *Frontend Engineer* (Angular/jQuery) paired with a *React/TypeScript* role.
- **False-Positive Token Traps:** Resumes mentioning `"Google Sheets"`, `"Good leadership"`, `"React"`, or `"REST"` to verify that `go` and `r` never trigger false matches.
- **Tooling Overlap, Wrong Function:** e.g., A candidate who only uses *Docker* and *SQL* for manual QA paired with a *Senior Data Engineer* pipeline role.

### 3.3 Sparse Fresh-Grad & Entry-Level Coverage
At least **30% of pairs (36/120)** feature **fresh-graduate or career-switcher resumes** (short 1-page resumes, academic/hackathon projects, internships, or bootcamps instead of years of full-time titles) to prevent ranking models from unfairly penalizing shorter resumes.

---

## 4. Evaluation Slices & Metrics

In addition to overall ranking metrics (`NDCG@10`, `MRR`, `Precision@5`), every experiment will report metrics broken down by **three mandatory slices**:

1. **Experience Slice:** `Fresh Grad / Entry-Level (0–1 yr)` vs. `Experienced (2+ yrs)` — ensures the ranker does not bury qualified fresh grads.
2. **Resume Length Slice:** `Short (< 250 words)` vs. `Long (≥ 250 words)` — detects length bias in keyword/BM25 and embedding scoring.
3. **Role Family Slice:** `AI/ML`, `Backend`, `Frontend`, and `Data` reported separately — catches regressions that hide inside global averages.

---

## 5. Freezing, Versioning & Anti-Leakage Protocol

To guarantee that **nobody tunes hyperparameters or prompts directly on the final holdout test set**:

1. **Strict Split:** Divide the 120 pairs into:
   - `dev` split (**40 pairs**, 33%): Used for prompt iteration, threshold tuning, and feature debugging.
   - `test` holdout split (**80 pairs**, 67%): **Read-only frozen benchmark** executed only at milestone gates.
2. **Canonical File Naming & SemVer:**
   - Stored as `data/eval/golden_eval_v1.0.jsonl` (one JSON object per pair with `pair_id`, `role_family`, `experience_slice`, `length_slice`, `label`, `is_hard_negative`, `rationale`).
   - Any label correction or added pair requires a new immutable version (`v1.1`, `v2.0`)—never overwrite an existing released file in place.
3. **SHA-256 Checksum Freeze:**
   - Generate and commit the checksum in `data/eval/golden_eval_v1.0.sha256` using:
     ```bash
     certutil -hashfile data\eval\golden_eval_v1.0.jsonl SHA256
     ```
     *(On Linux/macOS: `sha256sum data/eval/golden_eval_v1.0.jsonl > data/eval/golden_eval_v1.0.sha256`)*
   - CI / test scripts verify the SHA-256 digest before scoring so silent edits to the holdout set fail immediately.
4. **Access & Audit Discipline:** Every experiment log records the exact dataset version (`v1.0`), SHA-256 hash, model/weights version, and per-slice metric table.