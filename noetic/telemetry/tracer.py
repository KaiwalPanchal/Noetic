"""OpenTelemetry Distributed Tracing & Telemetry for Noetic.

Instruments LLM calls and pipeline executions with GenAI semantic conventions.
"""

from __future__ import annotations

from contextlib import contextmanager
import time
import os
import warnings
from typing import Generator

from opentelemetry.trace import NoOpTracer, Status, StatusCode


def _configured_tracer():
  if not (os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT") or os.getenv("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT")):
    return NoOpTracer()
  try:
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    exporter = OTLPSpanExporter(timeout=3)
    provider = TracerProvider()
    provider.add_span_processor(BatchSpanProcessor(exporter))
    return provider.get_tracer("noetic")
  except (ImportError, ValueError):
    warnings.warn("OTLP disabled: check HTTP exporter installation and configuration")
    return NoOpTracer()


tracer = _configured_tracer()


@contextmanager
def operation(kind: str, **attributes):
  # Error details can contain the original prompt, credentials or vault paths.
  with tracer.start_as_current_span(kind, record_exception=False, set_status_on_exception=False) as span:
    for key, value in attributes.items():
      span.set_attribute("noetic." + key, value)
    try:
      yield span
    except Exception:
      span.set_status(Status(StatusCode.ERROR))
      raise


@contextmanager
def trace_agent_call(
    agent_name: str,
    model: str | None = None,
    prompt_chars: int = 0,
) -> Generator[dict, None, None]:
  """Context manager to instrument an agent execution with OpenTelemetry."""
  start_time = time.time()
  metadata: dict = {
      "prompt_chars": prompt_chars,
      "completion_chars": 0,
      "cost_usd": None,
      "ok": True,
      "error": None,
  }

  with operation("noetic.agent") as span:
    span.set_attribute("gen_ai.system", agent_name)
    if model:
      span.set_attribute("gen_ai.request.model", model)
    span.set_attribute("gen_ai.usage.prompt_chars", prompt_chars)

    try:
      yield metadata
    except Exception as exc:
      metadata["ok"] = False
      metadata["error"] = str(exc)
      raise
    finally:
      latency_ms = (time.time() - start_time) * 1000.0
      span.set_attribute("gen_ai.latency_ms", latency_ms)
      if metadata.get("cost_usd") is not None:
        span.set_attribute("gen_ai.usage.cost_usd", metadata["cost_usd"])
      if metadata.get("completion_chars"):
        span.set_attribute(
            "gen_ai.usage.completion_chars", metadata["completion_chars"]
        )

      if metadata.get("ok"):
        span.set_status(Status(StatusCode.OK))
      else:
        span.set_status(Status(StatusCode.ERROR))
