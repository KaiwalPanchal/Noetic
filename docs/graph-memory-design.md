# Evidence-backed graph memory

Noetic's local graph is an optional index over source notes, not the canonical store. It is separate from the existing Liminal sidecar. The source remains authoritative and every stored claim must identify a source and an exact supporting passage. Ingest is opt-in because extraction can send the selected note to the configured model provider. Private and outside-vault paths must be rejected before reading or sending content.

## Intended knowledge model

The following describes the direction for the system. The current extraction prompt asks for supported entities and relationships, but it does not guarantee complete recognition, alias resolution, cross-source synthesis, or contradiction detection.

- Entities: people, organisations, projects, places, tools and concepts, with aliases when supported.
- Events and actions: what was done, by whom, to what, when and how. Model an action as a node so it can have participants, a goal, a method, a time and evidence without losing context.
- Goals, motives and outcomes: link actions to a stated goal or reason only when the source supports it. Distinguish direct statements from inferences. Unknown is unknown, not a guessed motive.
- Themes and abstractions: generalisations such as “short feedback loops improve learning” can link to the specific actions and sources that support them. Keep them labelled as inferences or hypotheses; do not erase the specifics.
- Patterns: cross-source hypotheses with multiple independently identifiable supporting passages. A similarity or single occurrence is a candidate, not proof of a pattern. Represent counterexamples and contradictions as well as support.

Relationships should be directional and typed, such as PERFORMED, ACTED_ON, PURSUED, MOTIVATED_BY, USED, PRODUCED, SUPPORTS, CONTRADICTS and INSTANCE_OF. Retain the actual verb or wording as context when a fixed type would lose meaning. Do not treat association as causation.

## Operating principles

Preserve source identity even when two documents have identical text. Reindexing one source must replace its own claims atomically without deleting another source's evidence. Deletion and privacy changes need explicit index cleanup using graph-forget; the index is a derived copy and is not automatically synchronized. Resolve aliases cautiously; shared names alone do not prove identity. Search should return claims and their evidence, not a confident answer based on inferred motives. A future synthesis layer can combine semantic, keyword, entity and graph signals, but must report the evidence and uncertainty for each result.

## Mem0 comparison

Mem0 offers useful ideas for entity linking and hybrid retrieval, but its current OSS migration documentation describes removing the external graph store and does not expose typed relations as a queryable graph. It is therefore a potential retrieval component, not a replacement for Noetic's inspectable typed graph. See https://github.com/mem0ai/mem0/blob/main/docs/migration/oss-v2-to-v3.mdx. Benchmark figures from its managed service should not be assumed for a local implementation.

## Local graph commands (experimental)

`noetic graph-ingest "inbox/example.md" --vault /path/to/vault` extracts one non-private note with the configured agent and stores extracted claims, quotations and a source hash in `.noetic/graph-memory.sqlite3` (or the legacy state directory if configured by the existing migration behavior). This sends the selected note to the configured agent provider. `noetic graph-search "Asha" --vault /path/to/vault` finds node IDs, and `noetic graph-neighbors NODE_ID --vault /path/to/vault` displays connected claims, supporting quotations and whether each was observed or inferred. `noetic graph-related NODE_ID --vault /path/to/vault` suggests same-label, same-type nodes across sources without merging them. `noetic graph-forget "inbox/example.md" --vault /path/to/vault` removes that source and its claims. Back up or delete the SQLite file along with other private vault state. Pipeline run logs can also retain extracted claims and need separate cleanup.

The extractor can make mistakes: an exact quote verifies the quote exists, not that the interpretation is correct. Cross-source identity resolution, automatic pattern synthesis, semantic retrieval and automatic sync on note changes are not yet implemented. Re-ingest a changed note or forget deleted/private notes explicitly. No claims have been tested against a live model by these storage tests.
