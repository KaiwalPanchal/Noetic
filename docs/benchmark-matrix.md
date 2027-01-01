# Noetic Multi-Harness & Multi-Model Benchmark

Historical [record](benchmark-matrix.json) from October 2026. Six of eight attempts returned schema-valid results. Both Claude CLI attempts hit quota. Only ingest and draft were recorded. Individual cells have one attempt each. There are no measured costs, token counts, semantic grades or reliable model rankings. Requested identifiers are historical labels. No current availability is assumed.

Run `python tools/benchmark_matrix.py` for a credential-free preflight. It resolves all five schemas including research. These are isolated prompt fixtures, not full workflows. Research receives fixed evidence without live search. Ingest uses the legacy framework schema rather than the two-stage production compiler. With authorized access, pass `--live --repeats 3` to invoke the configured providers. Calls may consume quota or money and transmit fixture prompts. Tools are disabled where supported. A temporary working directory does not isolate an agent runtime. Results go to .noetic by default. Unavailable harnesses are skipped with a diagnostic. Historical artifacts are preserved. New runs derive required field names from each schema and request the briefing narrative. Do not pool the older prompts with the revised fixtures.

| Harness | Model | Workflow | Status | Latency (s) | Schema Valid | Cost ($) |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: |
| `agy` | `gemini-3.8-flash-low` | `ingest` | `SUCCESS` | 21.31s | ✅ Yes | N/A |
| `agy` | `claude-sonnet-4-6` | `ingest` | `SUCCESS` | 38.57s | ✅ Yes | N/A |
| `agy` | `claude-opus-4-6-thinking` | `ingest` | `SUCCESS` | 71.02s | ✅ Yes | N/A |
| `agy` | `gemini-3.8-flash-high` | `ingest` | `SUCCESS` | 102.16s | ✅ Yes | N/A |
| `agy` | `gemini-3.8-flash-low` | `draft` | `SUCCESS` | 22.1s | ✅ Yes | N/A |
| `agy` | `gemini-3.8-flash-high` | `draft` | `SUCCESS` | 168.08s | ✅ Yes | N/A |
| `claude` | `sonnet` | `ingest` | `QUOTA_429` | 3.79s | ❌ No (1 errs) | N/A |
| `claude` | `opus` | `ingest` | `QUOTA_429` | 3.5s | ❌ No (1 errs) | N/A |

## Attempts by configuration

Latency includes failures. Nearest-rank percentiles require repeated attempts. Missing cost or token data is unknown. Schema success alone cannot establish factual accuracy.

| Harness | Model | Workflow | Valid / attempts | P50 s | P95 s | Reported USD |
|---|---|---|---:|---:|---:|---:|
| agy | gemini-3.8-flash-low | ingest | 1/1 | N/A | N/A | N/A |
| agy | claude-sonnet-4-6 | ingest | 1/1 | N/A | N/A | N/A |
| agy | claude-opus-4-6-thinking | ingest | 1/1 | N/A | N/A | N/A |
| agy | gemini-3.8-flash-high | ingest | 1/1 | N/A | N/A | N/A |
| agy | gemini-3.8-flash-low | draft | 1/1 | N/A | N/A | N/A |
| agy | gemini-3.8-flash-high | draft | 1/1 | N/A | N/A | N/A |
| claude | sonnet | ingest | 0/1 | N/A | N/A | N/A |
| claude | opus | ingest | 0/1 | N/A | N/A | N/A |
