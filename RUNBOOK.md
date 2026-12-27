# On-Call Runbook: 30-Second Emergency Rollback (`resume-matcher-ai`)

## Trigger Conditions
- `p95_latency > 200 ms` across `/api/v1/match`
- Spike in `5xx` errors, LLM timeouts, or malformed JSON responses
- `unknown_skill_rate > 15%` or `PSI > 0.20` accompanied by suspected ranking/fairness regression

## 30-Second Emergency Rollback Steps
1. **Disable ML/LLM layers via feature flag (0–10s):**
   Set `MATCHER_MODE=deterministic_only` (and disable external LLM tip calls) in your deployment environment/config:
   ```cmd
   set MATCHER_MODE=deterministic_only
   set ENABLE_LLM_TIPS=false
   set PYTHONPATH=.