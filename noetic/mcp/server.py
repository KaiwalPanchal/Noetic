"""Model Context Protocol (MCP) Native Server for Noetic.

Complies with MCP 2.x specification exposing knowledge base resources and
operational tools over stdio, SSE, or streamable-http.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from mcp.server.mcpserver import MCPServer
from noetic.knowledge.config import find_vault, load_config
from noetic.gates.policy_gate import (
    SecurityViolation,
    validate_python_ast,
    validate_vault_path,
)


def create_mcp_server(vault_override: Path | None = None) -> MCPServer:
  """Instantiates and configures the Noetic MCP Server."""
  server = MCPServer(
      name="Noetic",
      version="0.3.0",
      description="Autonomous agent harness and taste engine for personal knowledge vaults",
  )

  def _get_cfg():
    if vault_override:
      from noetic.knowledge.config import Config, config_file

      cfg_file = config_file(vault_override)
      data = json.loads(cfg_file.read_text(encoding="utf-8")) if cfg_file.exists() else {}
      return Config(vault_override, data)
    try:
      return load_config()
    except (Exception, SystemExit):
      return None

  # ── Resources ─────────────────────────────────────────────────────────────

  @server.resource("noetic://stances")
  def resource_stances() -> str:
    """Returns active taste stances and negative filters guiding project decisions."""
    cfg = _get_cfg()
    if not cfg:
      return "Vault configuration not loaded."
    interests = cfg.engine / "interests.md"
    if interests.exists():
      return interests.read_text(encoding="utf-8")
    stances_dir = cfg.engine / "01-taste-graph" / "stances"
    if stances_dir.exists():
      files = sorted(stances_dir.glob("*.md"))
      if files:
        return "\n\n---\n\n".join(f.read_text(encoding="utf-8") for f in files)
    return "No active stances found in vault."

  @server.resource("noetic://status")
  def resource_status() -> str:
    """Returns the current operating status and recent run activity."""
    cfg = _get_cfg()
    if not cfg:
      return json.dumps({"status": "no_vault", "active": False})
    runs_dir = cfg.state_dir / "runs"
    runs = sorted(runs_dir.glob("*.json"), reverse=True)[:5] if runs_dir.exists() else []
    recent = []
    for f in runs:
      try:
        data = json.loads(f.read_text(encoding="utf-8"))
        recent.append({"id": data.get("id"), "status": data.get("status"), "command": data.get("command")})
      except Exception:
        continue
    return json.dumps({"owner": cfg.owner, "agent": cfg.agent, "recent_runs": recent}, indent=2)

  @server.resource("noetic://frameworks")
  def resource_frameworks() -> str:
    """Lists available approved thinking frameworks and mental models in the vault."""
    cfg = _get_cfg()
    if not cfg or not cfg.frameworks.exists():
      return "[]"
    from noetic.knowledge.stack import check_framework_trust
    require_app = cfg.mcp_serve_policy.get("require_approved", True) if hasattr(cfg, "mcp_serve_policy") else True
    verify_h = cfg.mcp_serve_policy.get("verify_hash", True) if hasattr(cfg, "mcp_serve_policy") else True
    names = []
    for f in sorted(cfg.frameworks.glob("*.md")):
      if f.name.lower() in ("readme.md", "index.md"):
        continue
      ok, _ = check_framework_trust(f, include_unapproved=not require_app, verify_hash=verify_h)
      if ok:
        names.append(f.stem)
    return json.dumps(names, indent=2)

  @server.resource("noetic://frameworks/catalog")
  def resource_frameworks_catalog() -> str:
    """JSON catalog of all approved frameworks (slug, title, razor, admission_score, tiers, domain_tags)."""
    cfg = _get_cfg()
    if not cfg or not cfg.frameworks.exists():
      return "[]"
    from noetic.knowledge.stack import check_framework_trust, parse_framework_note
    require_app = cfg.mcp_serve_policy.get("require_approved", True) if hasattr(cfg, "mcp_serve_policy") else True
    verify_h = cfg.mcp_serve_policy.get("verify_hash", True) if hasattr(cfg, "mcp_serve_policy") else True
    catalog = []
    for f in sorted(cfg.frameworks.glob("*.md")):
      if f.name.lower() in ("readme.md", "index.md"):
        continue
      ok, _ = check_framework_trust(f, include_unapproved=not require_app, verify_hash=verify_h)
      if not ok:
        continue
      data = parse_framework_note(f)
      catalog.append({
          "slug": data["slug"],
          "title": data["framework_name"],
          "razor": data["razor"],
          "admission_score": data["admission_score"],
          "tiers": data["tiers"],
          "domain_tags": data["domain_tags"],
      })
    return json.dumps(catalog, indent=2, ensure_ascii=False)

  @server.resource("noetic://frameworks/{slug}")
  def resource_framework(slug: str) -> str:
    """Returns full markdown note of approved framework."""
    cfg = _get_cfg()
    if not cfg:
      return "Vault configuration not loaded."
    from noetic.knowledge.stack import resolve_framework_path
    try:
      fw_path = resolve_framework_path(cfg.frameworks, slug)
    except ValueError as exc:
      return f"Error: {exc}"
    from noetic.knowledge.stack import check_framework_trust
    require_app = cfg.mcp_serve_policy.get("require_approved", True) if hasattr(cfg, "mcp_serve_policy") else True
    verify_h = cfg.mcp_serve_policy.get("verify_hash", True) if hasattr(cfg, "mcp_serve_policy") else True
    ok, err = check_framework_trust(fw_path, include_unapproved=not require_app, verify_hash=verify_h)
    if not ok:
      if err == "APPROVAL_HASH_MISMATCH":
        return "APPROVAL_HASH_MISMATCH"
      return f"Error: {err}"
    return fw_path.read_text(encoding="utf-8")

  def _json(obj) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False)

  def _projects(cfg) -> dict:
    from noetic.knowledge import registry
    return {"projects": registry.load_projects(cfg) if cfg else []}

  def _quests(cfg) -> dict:
    from noetic.knowledge import registry
    return {"quests": registry.load_quests(cfg) if cfg else []}

  def _briefing(cfg) -> dict:
    # Deterministic and path-confined: reads only wiki projects/quests/log, never the profile.
    from workflows.briefing.pipeline import build_briefing
    if not cfg:
      return {"error": "Vault not loaded", "projects": [], "quests": [], "gates": [], "stale": [], "log_tail": []}
    return build_briefing(cfg)

  @server.resource("noetic://projects")
  def resource_projects() -> str:
    """Projects from <overmind>/wiki/projects frontmatter (status, goal, next action, staleness, gate)."""
    return _json(_projects(_get_cfg())["projects"])

  @server.resource("noetic://quests")
  def resource_quests() -> str:
    """Quests from <overmind>/wiki/quests (status, due, overdue)."""
    return _json(_quests(_get_cfg())["quests"])

  @server.resource("noetic://briefing")
  def resource_briefing() -> str:
    """Deterministic briefing: focus, gates, projects, quests, stale items, log tail."""
    return _json(_briefing(_get_cfg()))

  # ── Tools ─────────────────────────────────────────────────────────────────

  @server.tool()
  def validate_thread(file_path: str, limit: int = 280) -> dict:
    """Validates a Twitter/X thread draft file against character limits and URL weighting."""
    cfg = _get_cfg()
    if not cfg:
      return {"ok": False, "error": "Vault configuration not found."}

    try:
      safe_file = validate_vault_path(file_path, cfg.vault)
    except SecurityViolation as e:
      return {"ok": False, "error": f"Security violation: {e}"}

    if not safe_file.exists():
      return {"ok": False, "error": f"File not found: {file_path}"}

    from noetic.tools.tweets import weighted_length
    content = safe_file.read_text(encoding="utf-8")
    import re
    chunks = re.split(r"(?=###\s+Tweet\s+\d+)", content)
    tweets = []
    all_passed = True

    for chunk in chunks:
      chunk = chunk.strip()
      if not chunk or not chunk.startswith("###"):
        continue
      lines = chunk.splitlines()
      header = lines[0].strip()
      body = "\n".join(lines[1:]).strip()
      body = re.split(r"\n---\s*(\n|$)", body)[0].strip()
      count = weighted_length(body)
      ok = count <= limit and bool(body)
      all_passed &= ok
      tweets.append({"header": header, "length": count, "limit": limit, "passed": ok})

    return {"ok": True, "all_passed": all_passed, "total_tweets": len(tweets), "tweets": tweets}

  @server.tool()
  def inspect_code_safety(code: str) -> dict:
    """Performs pre-execution AST static analysis on Python code to verify execution safety."""
    try:
      validate_python_ast(code)
      return {"safe": True, "violations": []}
    except SecurityViolation as e:
      return {"safe": False, "violations": [str(e)]}

  @server.tool()
  def check_json_schema(data: dict, schema_name: str) -> dict:
    """Validates arbitrary structured output against an Noetic JSON schema."""
    from noetic.orchestration.loader import find_resource
    try:
      schema_file = find_resource("schemas", f"{schema_name}.json")
    except FileNotFoundError:
      return {"ok": False, "error": f"Schema '{schema_name}' not found."}

    import jsonschema
    schema = json.loads(schema_file.read_text(encoding="utf-8"))
    try:
      jsonschema.validate(instance=data, schema=schema)
      return {"ok": True, "valid": True, "errors": []}
    except jsonschema.ValidationError as err:
      return {"ok": True, "valid": False, "errors": [err.message]}

  @server.tool()
  def get_active_stances() -> dict:
    """Returns structured list of user's core stances and negative filters."""
    cfg = _get_cfg()
    if not cfg:
      return {"error": "Vault not loaded"}
    interests_file = cfg.engine / "interests.md"
    content = interests_file.read_text(encoding="utf-8") if interests_file.exists() else ""
    return {"owner": cfg.owner, "content": content}

  @server.tool()
  def list_projects() -> dict:
    """Lists projects with status, goal, next action, staleness and gate. Never reads the private profile."""
    return _projects(_get_cfg())

  @server.tool()
  def get_briefing() -> dict:
    """Returns the deterministic Noetic briefing (what is next, what is blocked, what is stale)."""
    return _briefing(_get_cfg())

  @server.tool()
  def check_taste(text: str) -> dict:
    """Checks text against active taste rules (dogmas, banned phrases, banned patterns, required elements)."""
    cfg = _get_cfg()
    if not cfg:
      return {"ok": False, "violations": ["Vault not loaded"]}
    from noetic.gates import taste
    rules = taste.load(cfg)
    if not rules:
      return {"ok": True, "violations": []}
    viols = taste.violations(rules, text)
    return {"ok": len(viols) == 0, "violations": viols}

  @server.tool()
  def recall(question: str) -> dict:
    """Recalls grounded context from Liminal graph-RAG or vault grep fallback."""
    cfg = _get_cfg()
    if not cfg:
      return {"source": "vault-grep", "status": "UNGROUNDED", "answer": "", "citations": [], "note": "Vault not loaded"}
    from noetic.knowledge.recall import recall as run_recall
    return run_recall(cfg, question)

  @server.tool()
  def get_framework(slug: str, include_unapproved: bool = False) -> dict:
    """Returns parsed data of approved framework."""
    cfg = _get_cfg()
    if not cfg:
      return {"ok": False, "error": "Vault configuration not loaded."}
    from noetic.knowledge.stack import resolve_framework_path
    try:
      fw_path = resolve_framework_path(cfg.frameworks, slug)
    except ValueError as exc:
      return {"ok": False, "error": str(exc)}
    if not fw_path.exists():
      return {"ok": False, "error": f"Framework '{slug}' not found."}
    from noetic.knowledge.stack import check_framework_trust, parse_framework_note
    verify_h = cfg.mcp_serve_policy.get("verify_hash", True) if hasattr(cfg, "mcp_serve_policy") else True
    ok, err = check_framework_trust(fw_path, include_unapproved=include_unapproved, verify_hash=verify_h)
    if not ok:
      return {"ok": False, "error": err}
    data = parse_framework_note(fw_path)
    data["ok"] = True
    return data

  @server.tool()
  def stack_frameworks(
      slugs: list[str],
      task: str = "",
      allow_order_precedence: bool = False,
      max_tokens: int = 4000,
      include_unapproved: bool = False,
  ) -> dict:
    """Synthesizes multiple cognitive frameworks into a unified constraint charter validating against synthesis_charter.json."""
    cfg = _get_cfg()
    if not cfg:
      return {"ok": False, "error": "Vault configuration not loaded."}
    from noetic.knowledge.stack import stack_frameworks_logic
    return stack_frameworks_logic(
        cfg,
        slugs=slugs,
        task=task,
        allow_order_precedence=allow_order_precedence,
        max_tokens=max_tokens,
        include_unapproved=include_unapproved,
    )

  @server.tool()
  def audit_against_frameworks(
      diff_or_text: str,
      frameworks: list[str],
      include_unapproved: bool = False,
  ) -> dict:
    """Scores content against stacked heuristics and anti-patterns."""
    cfg = _get_cfg()
    if not cfg:
      return {"ok": False, "error": "Vault configuration not loaded."}
    from noetic.knowledge.stack import audit_against_frameworks_logic
    return audit_against_frameworks_logic(
        cfg,
        diff_or_text=diff_or_text,
        frameworks=frameworks,
        include_unapproved=include_unapproved,
    )

  return server


def main():
  """Console entry point for `noetic-mcp`."""
  parser = argparse.ArgumentParser(description="Noetic Model Context Protocol (MCP) Server")
  parser.add_argument("--transport", choices=["stdio", "sse", "streamable-http"], default="stdio",
                      help="MCP transport protocol (default: stdio)")
  parser.add_argument("--vault", type=str, default=None, help="Path to markdown vault directory")
  parser.add_argument("--port", type=int, default=8000, help="Port for SSE/HTTP transport (default: 8000)")
  args = parser.parse_args()

  vault_dir = Path(args.vault).resolve() if args.vault else None
  server = create_mcp_server(vault_dir)

  if args.transport == "stdio":
    server.run(transport="stdio")
  elif args.transport == "sse":
    server.run(transport="sse", port=args.port)
  else:
    server.run(transport="streamable-http", port=args.port)


if __name__ == "__main__":
  main()
