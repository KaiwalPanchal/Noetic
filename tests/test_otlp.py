"""Opt-in exporter integration using a loopback HTTP receiver and a real workflow failure."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import os
import subprocess
import sys
import threading

import pytest


def test_ingest_failure_exports_nested_redacted_spans(tmp_path):
    pytest.importorskip("opentelemetry.exporter.otlp.proto.http.trace_exporter")
    from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest
    from opentelemetry.proto.trace.v1.trace_pb2 import Status

    received = []

    class Receive(BaseHTTPRequestHandler):
        def do_POST(self):
            received.append((self.path, self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200)
            self.send_header("Content-Type", "application/x-protobuf")
            self.end_headers()

    with HTTPServer(("127.0.0.1", 0), Receive) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("OTEL_")}
        env.update(OTEL_EXPORTER_OTLP_ENDPOINT=f"http://127.0.0.1:{server.server_port}",
                   NO_PROXY="127.0.0.1", PYTHONUTF8="1")
        try:
            process = subprocess.run([sys.executable, "-c", """
from pathlib import Path
import sys
from noetic.knowledge.config import Config
from noetic.orchestration.cli import execute
from noetic.orchestration.registry import discover
discover()
execute(Config(Path(sys.argv[1]), {}), "ingest",
        {"source": "PRIVATE-PASSAGE", "agent": "unavailable-local-adapter"})
""", str(tmp_path)], env=env, capture_output=True, timeout=25)
        finally:
            server.shutdown()
            thread.join()
    assert process.returncode == 1 and b"UNKNOWN_AGENT" in process.stdout, process.stderr
    spans = []
    for path, body in received:
        assert path == "/v1/traces"
        assert b"PRIVATE-PASSAGE" not in body and b"UNKNOWN_AGENT" not in body
        request = ExportTraceServiceRequest.FromString(body)
        spans.extend(span for resource in request.resource_spans
                     for scope in resource.scope_spans for span in scope.spans)
    pipeline, = [s for s in spans if s.name == "noetic.pipeline"]
    step, = [s for s in spans if s.name == "noetic.step"]
    attempts = [s for s in spans if s.name == "noetic.agent"]
    assert step.parent_span_id == pipeline.span_id
    assert attempts and all(s.parent_span_id == step.span_id for s in attempts)
    assert all(s.status.code == Status.STATUS_CODE_ERROR and not s.events for s in spans)
    assert "gen_ai.usage.prompt_chars" in {a.key for a in attempts[0].attributes}


def test_bad_batch_configuration_does_not_abort_offline_use():
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("OTEL_")}
    env.update(OTEL_EXPORTER_OTLP_ENDPOINT="http://127.0.0.1:4318",
               OTEL_BSP_MAX_QUEUE_SIZE="64", OTEL_BSP_MAX_EXPORT_BATCH_SIZE="512")
    result = subprocess.run([sys.executable, "-c",
        "from noetic.telemetry import tracer; print(type(tracer).__name__)"],
        env=env, capture_output=True, timeout=20, check=True)
    assert b"NoOpTracer" in result.stdout and b"OTLP disabled" in result.stderr


def test_offline_workflow_ignores_bad_sdk_environment(tmp_path):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("OTEL_")}
    env.update(OTEL_SPAN_ATTRIBUTE_COUNT_LIMIT="bad", PYTHONUTF8="1")
    result = subprocess.run([sys.executable, "-c", """
from pathlib import Path
import sys
from noetic.knowledge.config import Config
from noetic.orchestration.run import Run
run = Run(Config(Path(sys.argv[1]), {}), "ingest", {})
assert run.step("offline", lambda: "ok") == "ok"
assert "opentelemetry.sdk.trace" not in sys.modules
""", str(tmp_path)], env=env, capture_output=True, timeout=20)
    assert result.returncode == 0, result.stderr.decode()
