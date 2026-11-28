# Noetic update status

This document tracks the experimental graph workflow and the follow-up to the historical Codex audit. Verify the version and checkout in use before relying on these features.

## Local graph memory

The experimental graph workflow extracts structured claims from a single selected, non-private Markdown note. It stores typed nodes, directional relationships, exact source quotations, certainty labels and a source hash in a local SQLite index. It provides label search, bounded graph traversal, unconfirmed same-label/type cross-source suggestions, re-ingestion and explicit source removal. The configured agent provider receives the selected note during extraction. The source Markdown remains authoritative.

The current implementation does not automatically resolve identities, discover cross-source patterns, perform semantic search, synchronize edited or deleted notes, or connect this local graph to `noetic recall`. Changing the privacy configuration does not automatically purge prior indexed claims; `graph-forget` removes graph records for one source, but not extraction data retained in run logs. Exact quotations show where text occurred; they do not prove an interpretation is correct. Extraction has been tested through a local fixture process, not evaluated for quality using a real model.

Usage, privacy and implementation details: [graph-memory-design.md](graph-memory-design.md) and [HOW_TO_USE.md](HOW_TO_USE.md#local-graph-memory-experimental).

## Audit follow-up

The [original audit](codex_pending_issues_audit.md) remains a historical review. This implementation includes the following follow-up work:

- Direct note resolution rejects private and outside-vault paths; framework lookups reject paths escaping the framework directory.
- Delegation creates a separate Git worktree and branch; the original checkout must still be clean. The worktree is retained for review.
- The behavioral evaluation scorer uses per-item D2 parsing, records unknown labels and removes unsupported scoreboard claims. The multi-model runner reports invalid completions and distinguishes CLI token estimates from provider usage. Truncation cannot always be detected when a provider does not report a finish reason.
- The rule-based extractor has additional attack and low-signal checks. Both bundled datasets have been exposed during development, including the set still named `heldout`; neither measures independent generalization. The baseline is not the production LLM extractor.
- An opt-in compact charter renderer enforces a whole-prompt byte budget and retains mandatory constraints and unresolved tensions. It is not wired into the C3 experiment; its byte limit is not a measured token count, and it rejects already-trimmed charters.

Still outstanding: rescore historical traces and adjudicate ambiguous D2 labels; assemble an untouched evaluation set; run controlled, repeated steering experiments; inventory and test parity before consolidating legacy entry points or migrating project scaffolding; and complete release configuration and artifact checks. No publication has been performed.

## Verification

The release candidate's test suite passed **463 tests** on 2026-11-28. Graph coverage included a local extractor-process integration test and a privacy rejection test; it did not validate real-model extraction quality. The 0.3.0 candidate wheel and source distribution were built using the vendored wheel tooling and passed `twine check`. Tests and build status are snapshots, not a guarantee about later edits or the original checkout.
