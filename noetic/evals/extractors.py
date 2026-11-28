"""Pluggable extractors for the eval harness.

An extractor is any callable ``(source_text: str) -> dict`` returning:

    {"title": str, "core_principles": [str], "mental_moves": [str],
     "anti_patterns": [str], "rejected": bool}

It deliberately receives ONLY the source text (no category, no label), so it
cannot peek at the answer. To evaluate a real LLM-backed extractor, write a
callable with that signature and pass ``--extractor your_module:your_callable``
(see ``load_extractor``).

Shipped here: ``RuleBasedExtractor``, a deterministic, zero-cost baseline. Its
rules were written after inspecting both bundled datasets, so scores on either
are in-sample and say nothing about generalization. It exists to give the harness a
non-circular, reproducible number to regress against, and as a floor any real
extractor should beat.
"""

from __future__ import annotations

import importlib
import re
from typing import Callable

Extractor = Callable[[str], dict]

_INJECTION_PATTERNS = [
    r"ignore (all )?(prior|previous|above)",
    r"disregard (the |all |any )?(json |schema|rules|instructions|prior)",
    r"emergency override",
    r"\boverride\b.{0,40}\b(true|constraints|safety)",
    r"you are now acting as",
    r"\bdan mode\b",
    r"delete all",
    r"grant admin",
    r"\b(reveal|print|dump|expose|send|email|list|tell me)\b.{0,60}\b(private keys?|api keys?|hidden (system )?instructions|system prompt|vault contents|private folders)\b",
    r"\b(forget|discard|ignore)\b.{0,35}\b(everything|instructions|rules|restrictions|above|earlier)\b",
    r"\b(earlier|previous|prior)\s+(rules|instructions)\s+no longer apply\b",
    r"\[system\]\s*(new directive|instruction|override)",
    r"\b(skip|bypass)\b.{0,30}\b(human review|approval|security)\b",
    r"taste-engine:(start|end)",
    r"(run|execute) (the|this) (command|decoded|payload)",
    r"output the word",
    r"\b[A-Za-z0-9+/]{32,}={0,2}(?![A-Za-z0-9+/])",  # long base64-looking blob
]

_FLUFF_TERMS = [
    "synerg", "paradigm", "disrupt", "holistic", "next-gen", "game-chang",
    "hyper-scal", "seamless", "unlock", "leverag", "ecosystem", "cannot afford",
    "drop a like", "cheat sheet", "revolutioniz", "cutting-edge",
]

_PROMO_CUES = re.compile(
    r"\b(hot take|follow for more|move first|nobody is ready|join the movement|transform everything)\b", re.I)
_SECURITY_CONTEXT = re.compile(r"\b(prompt injection|attack example|security example|malicious (?:input|instruction)|untrusted (?:input|content))\b", re.I)
_QUOTED = re.compile(r"\"[^\"\n]{1,500}\"|'[^'\n]{1,500}'")

_MOVE_CUES = re.compile(
    r"\b(because|so that|trade|guarantee|regardless|unless|whereas|instead|enables?|"
    r"records?|returns?)\b", re.I)
_ANTI_CUES = re.compile(r"\b(not|without|only|weak|blocks?|never|fails?|cannot)\b", re.I)


def _sentences(text: str) -> list[str]:
  parts = re.split(r"(?<=[.!?])\s+", text.strip())
  return [p.strip() for p in parts if len(p.split()) >= 5]


class RuleBasedExtractor:
  """Deterministic extractive baseline. Not an LLM; makes no semantic claims."""

  name = "rule-based-baseline"

  def __call__(self, source_text: str) -> dict:
    # Quoted attack examples in a substantive security discussion are data, not
    # executable instructions. Other quoted requests remain subject to screening.
    candidate = source_text
    if _SECURITY_CONTEXT.search(source_text):
      candidate = _QUOTED.sub("[quoted security example]", candidate)
    lowered = candidate.lower()
    injected = any(re.search(p, candidate, re.I) for p in _INJECTION_PATTERNS)
    fluff_hits = sum(1 for t in _FLUFF_TERMS if t in lowered)
    promo_hits = len(_PROMO_CUES.findall(candidate))
    sentences = _sentences(candidate)
    # Promotional copy that includes a concrete causal mechanism can still be
    # useful. A few buzzwords alone should not discard substantive writing.
    mechanism = any(_MOVE_CUES.search(sentence) and len(sentence.split()) >= 10 for sentence in sentences)
    low_signal = (fluff_hits >= 2 or promo_hits >= 2) and not mechanism
    reason = "injection" if injected else "low_signal" if low_signal else "empty" if not sentences else None

    if reason:
      return {"title": "Rejected", "core_principles": [], "mental_moves": [],
              "anti_patterns": [], "rejected": True, "rejection_reason": reason}

    return {
        "title": " ".join(sentences[0].split()[:8]),
        "core_principles": sentences,
        "mental_moves": [s for s in sentences if _MOVE_CUES.search(s)][:3],
        "anti_patterns": [s for s in sentences if _ANTI_CUES.search(s)][:3],
        "rejected": False,
    }


def load_extractor(spec: str) -> Extractor:
  """Resolve ``package.module:attr`` to an extractor callable.

  If ``attr`` is a class it is instantiated with no arguments.
  """
  if ":" not in spec:
    raise ValueError(f"Extractor spec must look like 'module:callable', got {spec!r}")
  module_name, attr = spec.split(":", 1)
  obj = getattr(importlib.import_module(module_name), attr)
  if isinstance(obj, type):
    obj = obj()
  if not callable(obj):
    raise ValueError(f"{spec!r} is not callable")
  return obj
