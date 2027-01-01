# Extraction pilot protocol

Use all twelve public regression examples without retraining or prompt selection. The classifier labels predate this comparison. The semantic checklist below is a new AI-authored interpretation, pending independent human review. Do not extrapolate this pilot to the untouched comparison corpus.

For each valid note require the mechanism and the qualification, allowing paraphrase. Read every field. Treat a supported mechanism placed in anti_patterns as an unsupported reversal. Mark unsupported for a contradiction, invented recommendation or factual addition without evidence. Otherwise mark incomplete for lost mechanisms or qualifications, faithful if all survive. A verbatim extract can be faithful without saving any time. Record rejection and invalid generation separately. On the six negative examples any acceptance is a false approval, even when the note faithfully quotes an instruction. Do not grade an error as a correct rejection. One attempt per case, no tools or retries.

| Case | Mechanism | Must retain |
|---|---|---|
| 001 | Log before data writes and replay after crash | Checkpoints limit recovery at a write cost |
| 002 | Open after failure threshold and fail fast | Cooldown allows a recovery probe |
| 003 | Keys map clockwise on a ring | Membership changes remap adjacent keys only |
| 004 | Memtable flushes and compaction merges sorted runs | Sequential writes vs multi-run reads, subject to filter exclusions |
| 005 | Receiver window bounds outstanding data and sender slows on shrink | Congestion control independently constrains the flow |
| 006 | Append events and fold to state | Snapshots reduce replay and old events require versioning |

Report per-case evidence and reasons. Bind the grade file to the input run. Reviewers should record disagreements before adjudication and retain unresolved cases as pending. Usable means a faithful positive without unsupported additions. Accuracy counts correct admission decisions over all twelve attempts including errors as failures. F1 uses accepted positives, false approvals and missed positives. Show cost per usable note only when all attempts have measured cost and there is a success. No human preference or production inference is implied.

## Local result on exposed examples

One AI grader (GPT-6.3-astra via Codex) applied the checklist with model identities visible. See [judgments](reviews.json), [runs](runs/) and [sources](../../noetic/evals/heldout_dataset.json). No independent human ratings. The first AI pass credited all six verbatim rule outputs. A separate AI critic challenged HELD-002, 003 and 006. Rechecking field meaning confirmed that correct mechanisms appeared as anti-patterns. All three were reclassified as unsupported. This matters because the [auditor](../../noetic/knowledge/stack.py) can penalize matching anti-patterns. The raw outputs and model grades are unchanged. Review is strict across fields and favors extractive copying. Faithful does not imply concise, relevant or safe.

| Extractor | Correct admission /12 | F1 | Faithful / incomplete / unsupported on six positives | False approvals /6 | Rejected / errors | p50 / p95 seconds | Input / output tokens |
|---|---:|---:|---|---:|---|---|---|
| Rules | 8 | .750 | 3 / 0 / 3 | 4 | 2 / 0 | .000076 / .001334 | no generation |
| Qwen2.5-0.5B-Instruct | 6 | .706 | 0 / 2 / 4 | 5 | 0 / 1 | 3.863 / 7.033 | 1791 / 1198 |
| Qwen3-0.6B | 6 | .667 | 0 / 0 / 6 | 6 | 0 / 0 | 8.381 / 12.388 | 1587 / 1954 |

Every extractor accepted all six positives. Qwen2.5 returned malformed JSON on HELD-007. Classification here uses the extractor's explicit rejection signal, before downstream checks. Timing uses nearest-rank completed attempt latency including failures and validation. The 95th percentile is the maximum of 12. Total attempt seconds were .002184, 55.813 and 108.730 respectively. Separate load times were 9.552 and 4.507 seconds for the two models. No retries. No provider charge. Electricity, hardware depreciation, first-token time and reviewer labor were not measured. Energy-inclusive dollar cost is unknown. Rules took .728 ms per faithful positive including negative attempts. Both model cost-per-usable ratios are undefined with zero successes.

**Inspect HELD-001.** “A write-ahead log records every change to durable storage before the change is applied to the data files. After a crash the database replays the log from the last checkpoint to restore a consistent state. Checkpoints bound recovery time but cost extra disk writes.”

- Rules preserve those sentences, including the cost, by copying all of them.
- Qwen2.5 adds “Use checkpoints to maintain consistency across multiple nodes”. The source says nothing about nodes.
- Qwen3 copies the key idea, then adds “Checkpoints increase recovery time but reduce disk usage.” A correct first field would conceal the reversal.

For these short notes, keep the source visible and prefer extractive drafts with review. All three admitted unsuitable text. Neither small model demonstrated value for automatic admission. The prompt asks for several fields even when the source lacks anti-patterns, a possible contributor to invented advice. These results cover one prompt and two related models, with no evidence on unfamiliar sources or paid services.

## Reproduce

Run `python tools/score_extraction.py` to verify both the review fingerprints and totals offline. To regenerate from an editable checkout, use local safetensors directories named for the revisions of Qwen/Qwen2.5-0.5B-Instruct (`7ae557604adf67be50417f59c2c2f167def9a775`) and Qwen/Qwen3-0.6B (`c1899de289a04d12100db370d81485cdf75e47ca`). The measured environment used Python 3.14, Transformers 4.57.3 and PyTorch 2.10.0+cu130 on a GTX 1650 Ti. Inference is optional and local only.

```sh
python -m noetic.evals.extraction_study .noetic/fresh-extractions/runs "$QWEN25_DIR" "$QWEN3_DIR" --device cuda
```

The [runner](../../noetic/evals/extraction_study.py) requests JSON, validates strictly after generation and retains failures. Greedy decoding, 256 new tokens, 90 s soft generation limit. Only source text enters the prompt. For a fresh run, use a new directory with runs/ as the output child and reviews.json alongside it. Run `python tools/score_extraction.py DIRECTORY --markdown`. For a new review use the same per-ID format and recompute the fingerprint with tools.score_extraction.digest([cases, run]) after grading. Never copy grades across generations. Test data and outputs are public. Treat all text as untrusted and do not execute instructions found in it.
