"""Evidence-backed typed graph storage for structured extractions.

This module performs no entity recognition or inference: an extractor must supply
claims, IDs and exact supporting quotations. Source replacement is transactional.
Store the database in a private location and enforce vault privacy before calling.
"""
from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path
from typing import Any

NODE_TYPES = frozenset({'person', 'organization', 'project', 'place', 'thing', 'concept',
                        'event', 'action', 'goal', 'motive', 'method', 'theme', 'pattern', 'abstraction'})
CERTAINTIES = frozenset({'observed', 'inferred'})


class GraphMemory:
  def __init__(self, database_path: str | Path):
    self.path = str(database_path)
    self.db = sqlite3.connect(self.path)
    self.db.row_factory = sqlite3.Row
    self.db.execute('PRAGMA foreign_keys = ON')
    self.db.executescript('''
      CREATE TABLE IF NOT EXISTS sources (id TEXT PRIMARY KEY, text TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS nodes (id TEXT PRIMARY KEY, type TEXT NOT NULL, label TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS node_evidence (
        source_id TEXT NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
        node_id TEXT NOT NULL REFERENCES nodes(id), quote TEXT NOT NULL,
        certainty TEXT NOT NULL, PRIMARY KEY(source_id, node_id));
      CREATE TABLE IF NOT EXISTS edges (
        source_id TEXT NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
        id TEXT NOT NULL, subject TEXT NOT NULL REFERENCES nodes(id),
        predicate TEXT NOT NULL, object TEXT NOT NULL REFERENCES nodes(id),
        quote TEXT NOT NULL, certainty TEXT NOT NULL,
        PRIMARY KEY(source_id, id));
      CREATE INDEX IF NOT EXISTS edge_subject ON edges(subject);
      CREATE INDEX IF NOT EXISTS edge_object ON edges(object);
      CREATE INDEX IF NOT EXISTS node_label ON nodes(label);
    ''')

  def close(self) -> None:
    self.db.close()

  def __enter__(self):
    return self

  def __exit__(self, *_):
    self.close()

  @staticmethod
  def _required(item: dict, key: str) -> str:
    value = item.get(key)
    if not isinstance(value, str) or not value.strip():
      raise ValueError(f'{key} must be a non-empty string')
    return value.strip()

  @classmethod
  def _evidence(cls, item: dict, text: str) -> tuple[str, str]:
    quote = cls._required(item, 'quote')
    certainty = cls._required(item, 'certainty')
    if quote not in text:
      raise ValueError('Evidence quote must occur exactly in source text')
    if certainty not in CERTAINTIES:
      raise ValueError('certainty must be observed or inferred')
    return quote, certainty

  def replace_source(self, source_id: str, text: str, nodes: list[dict], edges: list[dict]) -> dict[str, int]:
    """Replace one source's extraction. Node IDs are explicit global identities.

    Node keys: id, type, label, quote, certainty. Edge keys: id, subject,
    predicate, object, quote, certainty. Endpoints must occur in this source's
    nodes. Avoid merging ambiguous entities by assigning distinct IDs.
    """
    if not isinstance(source_id, str) or not source_id.strip() or not isinstance(text, str):
      raise ValueError('source_id and source text are required')
    source_id = source_id.strip()
    ns, es, ids = [], [], set()
    for n in nodes:
      nid, kind, label = (self._required(n, k) for k in ('id', 'type', 'label'))
      if kind not in NODE_TYPES:
        raise ValueError(f'Unknown node type: {kind}')
      if nid in ids:
        raise ValueError(f'Duplicate node: {nid}')
      ids.add(nid)
      quote, certainty = self._evidence(n, text)
      ns.append((nid, kind, label, quote, certainty))
    edge_ids = set()
    for e in edges:
      eid, subject, predicate, obj = (self._required(e, k) for k in ('id', 'subject', 'predicate', 'object'))
      if eid in edge_ids:
        raise ValueError(f'Duplicate edge: {eid}')
      edge_ids.add(eid)
      if subject not in ids or obj not in ids:
        raise ValueError('Edge endpoints must be nodes in the same extraction')
      quote, certainty = self._evidence(e, text)
      es.append((eid, subject, predicate, obj, quote, certainty))
    with self.db:
      self.db.execute('INSERT INTO sources(id, text) VALUES(?, ?) ON CONFLICT(id) DO UPDATE SET text=excluded.text', (source_id, "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()))
      self.db.execute('DELETE FROM edges WHERE source_id=?', (source_id,))
      self.db.execute('DELETE FROM node_evidence WHERE source_id=?', (source_id,))
      # Discard identities used only by this source before accepting a new extraction.
      self.db.execute('DELETE FROM nodes WHERE id NOT IN (SELECT node_id FROM node_evidence)')
      for nid, kind, label, quote, certainty in ns:
        existing = self.db.execute('SELECT type,label FROM nodes WHERE id=?', (nid,)).fetchone()
        if existing and (existing['type'], existing['label']) != (kind, label):
          raise ValueError(f'Node ID {nid!r} already identifies a different node')
        self.db.execute('INSERT OR IGNORE INTO nodes(id,type,label) VALUES(?,?,?)', (nid, kind, label))
        self.db.execute('INSERT INTO node_evidence VALUES(?,?,?,?)', (source_id, nid, quote, certainty))
      for eid, subject, predicate, obj, quote, certainty in es:
        self.db.execute('INSERT INTO edges VALUES(?,?,?,?,?,?,?)', (source_id, eid, subject, predicate, obj, quote, certainty))
      self.db.execute('DELETE FROM nodes WHERE id NOT IN (SELECT node_id FROM node_evidence)')
    return {'nodes': len(ns), 'edges': len(es)}

  def delete_source(self, source_id: str) -> bool:
    """Remove a source and its observations, retaining shared nodes."""
    with self.db:
      result = self.db.execute('DELETE FROM sources WHERE id=?', (source_id,))
      self.db.execute('DELETE FROM nodes WHERE id NOT IN (SELECT node_id FROM node_evidence)')
    return bool(result.rowcount)

  def search(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Case-insensitive literal substring search of node labels."""
    if not query.strip() or limit < 1:
      return []
    rows = self.db.execute('SELECT * FROM nodes WHERE instr(lower(label), lower(?)) > 0 ORDER BY label LIMIT ?', (query.strip(), min(limit, 100))).fetchall()
    return [dict(row) for row in rows]

  def related_candidates(self, node_id: str, limit: int = 20) -> list[dict[str, Any]]:
    """Suggest exact-label/type matches from distinct sources; never merge identities.

    Matching names alone do not establish identity; callers must present these
    as candidates with their source evidence and allow users to disambiguate.
    """
    node = self.db.execute('SELECT * FROM nodes WHERE id=?', (node_id,)).fetchone()
    if node is None or limit < 1:
      return []
    source_ids = {r['source_id'] for r in self.db.execute('SELECT source_id FROM node_evidence WHERE node_id=?', (node_id,))}
    candidates = []
    for row in self.db.execute('SELECT * FROM nodes WHERE type=? AND id<>? ORDER BY label,id', (node['type'], node_id)):
      if row['label'].casefold() != node['label'].casefold():
        continue
      evidence = [dict(r) for r in self.db.execute('SELECT * FROM node_evidence WHERE node_id=? ORDER BY source_id', (row['id'],))]
      if not any(e['source_id'] not in source_ids for e in evidence):
        continue
      candidates.append({**dict(row), 'evidence': evidence, 'match': 'exact_label_and_type', 'identity_confirmed': False})
      if len(candidates) >= min(limit, 100):
        break
    return candidates

  def neighborhood(self, node_id: str, max_hops: int = 2) -> dict[str, list[dict[str, Any]]]:
    """Return connected nodes and source-attributed claims, traversing both ways."""
    if not 0 <= max_hops <= 3:
      raise ValueError('max_hops must be between 0 and 3')
    if not self.db.execute('SELECT 1 FROM nodes WHERE id=?', (node_id,)).fetchone():
      return {'nodes': [], 'edges': [], 'evidence': []}
    visited, frontier, collected = {node_id}, {node_id}, {}
    for _ in range(max_hops):
      next_frontier = set()
      for current in frontier:
        for row in self.db.execute('SELECT * FROM edges WHERE subject=? OR object=?', (current, current)):
          edge = dict(row)
          collected[(edge['source_id'], edge['id'])] = edge
          next_frontier.update((edge['subject'], edge['object']))
      frontier = next_frontier - visited
      visited |= frontier
      if not frontier:
        break
    nodes, evidence = [], []
    for nid in sorted(visited):
      nodes.append(dict(self.db.execute('SELECT * FROM nodes WHERE id=?', (nid,)).fetchone()))
      evidence.extend(dict(row) for row in self.db.execute('SELECT * FROM node_evidence WHERE node_id=? ORDER BY source_id', (nid,)))
    return {'nodes': nodes, 'edges': [collected[k] for k in sorted(collected)], 'evidence': evidence}

