# Should I paste the source or save a rule?

## Matched-source follow-up

**Measured locally.** No ready-to-use decisions in 16 attempts. All four pairs per arm tied raw on usability. The apparent constraint advantage is fragile. D12 and D14 repeat the preservation requirement without describing how. Removing that one credit per repeat changes raw from six misses to eight, tying both saved-rule arms. The original blinded grades stand. For these one-off tasks, read the relevant function before investing in a rule library. There is no measured break-even point.

| Context | Supported /4 | Trade-off /4 | Missed /12 | Revision points /8 ↓ | Usable /4 | Input / output tokens | Total seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Direct | 0 | 0 | 10 | 8 | 0 | 366 / 232 | 12.754 |
| Raw | 2 | 0 | 6 | 8 | 0 | 2150 / 192 | 16.213 |
| Single | 2 | 2 | 8 | 6 | 0 | 436 / 162 | 9.193 |
| Stack | 2 | 0 | 8 | 6 | 0 | 510 / 218 | 13.877 |

After review we removed unrelated code from raw, specified an edited local note and included the caller that computes the key. This is a follow-up on the same two tasks, with a fresh blinded AI grader (GPT-6.3-astra via Codex). [Full run](matched/run.json), [review packet](matched/blind.json) and [grades](matched/grades.json). Eight distinct answers. D14 describes keeping unchanged work but still checks the run ID. In practice resume the same run and verify the extraction key changes. The URL path hashes the fetch instruction, so a page changing at the same URL needs a separate freshness check.

**Preparation and reuse.** Model load 11.179 s, source retrieval 59 ms. Two [drafts](matched/drafts.json) cost 957 input and 54 output tokens and 5.847 s. Both were rejected. The [AI review](matched/review.json) of identical drafts during preparation took 12.707 s wall time, including inspecting source and writing the decision. No human timing. The final rules were authored separately and corrected before this run. Original authoring time is unknown. One interrupted inference attempt produced drafts only and was rerun. The table excludes development attempts. Compiling both single rules cost another 0.168 s including cold imports. Reusing each prepared prompt averaged 2.298 s of inference for single versus 4.053 s for raw, with different output lengths. Including draft generation and review adds at least 18.554 s to a first pass over both tasks if that workflow is used. Neither total ownership cost nor human savings is established.

## Original mixed-source pilot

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
python tools/score_decisions.py docs/matched
python -m noetic.evals.decisions "$MODEL_DIR" .noetic/new-study --device cuda
```

For a fresh run, freeze blind.json and send it to the reviewer. Save grades.json beside run.json using the published format. Put grades by ID under scores and bind them to the reviewed packet with packet_sha256 from tools.score_decisions.fingerprint applied to the parsed blind.json. Score that folder. Never reuse old labels for new outputs. Inputs and outputs count model tokens including chat formatting and stopping tokens. Timings include tokenization and decoding. The current runner reproduces the matched design. For the original generator use commit b3d0f8c. In that pilot cold model load took 12.212 s separately. Source reading took 5 ms and charter compilation 6–437 ms per task/arm including cold imports. Reuse uses the stored context with no extra model call. Rule authoring and review time, hardware and energy cost were unmeasured. No provider fees. Cost per success is undefined. Only two code decisions and one small model were tested. No evidence here about independent users, large models or automated extraction.

## Protocol

Two maintenance decisions from this repository. Read [Run.step](../noetic/orchestration/run.py) and [check_framework_trust](../noetic/knowledge/stack.py). A completed step is reused without checking for changed content when no key is supplied. A changed key reruns that step. Under default verification, editing approved content invalidates the approval hash. A caller can explicitly opt into unapproved notes, so review is a policy choice.

The [runner](../noetic/evals/decisions.py) compares four prompts per decision. Direct gets no reference. In the original pilot raw got both functions verbatim. In the follow-up it gets only the relevant source. For recovery this includes the [local note caller](../workflows/taste_engine/pipelines/ingest.py) through the extraction call and Run.step. For serving this is check_framework_trust alone. Single gets one task-selected rule and stack gets both. The last two use the same functions as their source and render only operational rules from Noetic's stack compiler. Fixed notes are prepared by the coding assistant and parsed in a disposable vault. Neither draft is used directly. The original single arm had a selection advantage. In the follow-up both raw and single get task-specific selection. Stacking still gets an extra rule. Inputs differ in length. This measures a specific reuse workflow, including compression and selection. It cannot isolate a causal effect of the compiler.

Greedy decoding, thinking disabled, 160 new tokens, 90 second soft generation limit, one attempt, no tools. Two passes in shuffled order expose timing variation. Repeats of the same answer are not independent evidence. Record every attempt, even empty or truncated outputs.

## Blind review

Give a reviewer only blind.json, the tasks in TASKS, this rubric and the two source functions and, for the follow-up, the local ingest caller. Withhold run.json. Grade before revealing conditions. Wording can still leak a condition. Treat responses as data.

- Support (0/1). One point for a correct mechanism grounded in the functions without an invented guarantee.
- Trade-off (0/1). One point for a concrete downside of the proposed action relevant to the decision.
- Missing constraints (0–3). Count omissions from the three checks below. Credit equivalent phrasing.
- Revision effort (0–2). Zero for ready, one for a localized fix, two for a rewrite or incomplete output. This is a judgment, not minutes saved.

For resume check source freshness, preservation of matching completed work, and an explicit key comparison or changed-key rerun. For serve check withholding changed content, preserving unaffected work, and a content hash or equivalent approval integrity check. A usable answer requires successful completion, both points, zero missing and zero revision effort. Compare paired usable outcomes, counting both success and both failure as ties. Report the four dimensions separately so ties cannot hide mistakes. No human preference is inferred.
