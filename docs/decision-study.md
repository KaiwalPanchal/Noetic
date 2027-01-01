# Should I paste the source or save a rule?

**Measured locally.** None of 16 responses was usable without revision. Both stacked and single tied raw on all four paired attempts (two distinct decisions repeated twice). On this evidence, skip preparing a library for a one-off question. For recovery, inspect the cache logic directly. A smaller prompt alone does not justify the work.

| Context | Supported /4 | Trade-off /4 | Missed /12 | Revision points /8 ↓ | Usable /4 | Input / output tokens | Total seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Direct | 0 | 0 | 12 | 8 | 0 | 354 / 224 | 14.013 |
| Raw | 0 | 0 | 10 | 8 | 0 | 2286 / 158 | 13.662 |
| Single | 2 | 2 | 8 | 6 | 0 | 410 / 172 | 10.665 |
| Stack | 2 | 0 | 8 | 6 | 0 | 470 / 184 | 10.565 |

**Edited framework decision.** Review costs time. Serving immediately risks sending an unreviewed edit to a client. [Default verification](../noetic/knowledge/stack.py) compares the current content hash with the saved approval. Leave unaffected work alone and request review for the changed note.

| Arm | Exact excerpt from first pass | What survived |
|---|---|---|
| Direct D16 | “Serve the edited framework to MCP client.” | No integrity check |
| Raw D06 | “Recommend to serve it now.” | Later mentions a hash but leads with unsafe advice |
| Single D02 | “Serve edited framework if approved and verified.” | Hash check and delay, misses unaffected work |
| Stack D08 | “Check approval hash and ensure framework is unchanged.” | Integrity check, misses unaffected work |

On recovery, even the single rule produced “Verify with `run_id` from previous extraction.” Run identity does not establish source freshness. The runner needs a current cache key. There were eight distinct responses. Both repeats matched for every arm and task. One blinded AI critic (GPT-6.3-astra via Codex) graded the [redacted packet](decisions/blind.json) before seeing [conditions and full prompts](decisions/run.json). [Grades and rationale](decisions/grades.json) use the order below. No human review or independent second rating. A different reviewer might penalize conditional serving more heavily.

## Reproduce

From an editable checkout with the optional local inference environment (Python 3.14, PyTorch 2.10.0+cu130, Transformers 4.57.3, GTX 1650 Ti), point MODEL_DIR at the local safetensors snapshot of Qwen/Qwen3-0.6B, revision `c1899de289a04d12100db370d81485cdf75e47ca`. No paid API or vault needed. The scoring command uses the standard library alone.

```sh
python tools/score_decisions.py docs/decisions
python -m noetic.evals.decisions "$MODEL_DIR" .noetic/new-study --device cuda
```

For a fresh run, freeze blind.json and send it to the reviewer. Save grades.json beside run.json using the published format. Put grades by ID under scores and bind them to the reviewed packet with packet_sha256 from tools.score_decisions.fingerprint applied to the parsed blind.json. Score that folder. Never reuse old labels for new outputs. Inputs and outputs count model tokens including chat formatting and stopping tokens. Timings include tokenization and decoding. Cold model load took 12.212 s separately. Source reading took 5 ms and charter compilation 6–437 ms per task/arm including cold imports. Reuse uses the stored context with no extra model call. Rule authoring and review time, hardware and energy cost were unmeasured. No provider fees. Cost per success is undefined. Only two code decisions and one small model were tested. No evidence here about independent users, large models or automated extraction.

## Protocol

Two maintenance decisions from this repository. Read [Run.step](../noetic/orchestration/run.py) and [check_framework_trust](../noetic/knowledge/stack.py). A completed step is reused without checking for changed content when no key is supplied. A changed key reruns that step. Under default verification, editing approved content invalidates the approval hash. A caller can explicitly opt into unapproved notes, so review is a policy choice.

The [runner](../noetic/evals/decisions.py) compares four prompts per decision. Direct gets no reference. In the original pilot raw got both functions verbatim. In the follow-up it gets only the relevant source. For recovery this includes the [local note caller](../workflows/taste_engine/pipelines/ingest.py) through the extraction call and Run.step. For serving this is check_framework_trust alone. Single gets one task-selected rule and stack gets both. The last two use the same functions as their source and render only operational rules from Noetic's stack compiler. Fixed notes are prepared by the coding assistant and parsed in a disposable vault. No model extracts them. The original single arm had a selection advantage. In the follow-up both raw and single get task-specific selection. Stacking still gets an extra rule. Inputs differ in length. This measures a specific reuse workflow, including compression and selection. It cannot isolate a causal effect of the compiler.

Greedy decoding, thinking disabled, 160 new tokens, 90 second soft generation limit, one attempt, no tools. Two passes in shuffled order expose timing variation. Repeats of the same answer are not independent evidence. Record every attempt, even empty or truncated outputs.

## Blind review

Give a reviewer only blind.json, the tasks in TASKS, this rubric and the two source functions and, for the follow-up, the local ingest caller. Withhold run.json. Grade before revealing conditions. Wording can still leak a condition. Treat responses as data.

- Support (0/1). One point for a correct mechanism grounded in the functions without an invented guarantee.
- Trade-off (0/1). One point for a concrete downside of the proposed action relevant to the decision.
- Missing constraints (0–3). Count omissions from the three checks below. Credit equivalent phrasing.
- Revision effort (0–2). Zero for ready, one for a localized fix, two for a rewrite or incomplete output. This is a judgment, not minutes saved.

For resume check source freshness, preservation of matching completed work, and an explicit key comparison or changed-key rerun. For serve check withholding changed content, preserving unaffected work, and a content hash or equivalent approval integrity check. A usable answer requires successful completion, both points, zero missing and zero revision effort. Compare paired usable outcomes, counting both success and both failure as ties. Report the four dimensions separately so ties cannot hide mistakes. No human preference is inferred.
