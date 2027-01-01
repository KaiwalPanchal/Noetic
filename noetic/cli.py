"""Modern Typer CLI for Noetic.

Unifies developer tooling, MCP server launcher, evaluation suite,
and pipeline orchestration under clean developer ergonomics.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
  sys.stdout.reconfigure(encoding="utf-8")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
  sys.stderr.reconfigure(encoding="utf-8")

from rich.console import Console
from rich.table import Table
import typer

from noetic.knowledge.config import load_config
from noetic.gates.policy_gate import validate_python_ast

app = typer.Typer(
    name="noetic",
    help="Noetic: Autonomous agent harness, MCP protocol server, and taste engine for knowledge vaults.",
    no_args_is_help=True,
)
console = Console()


@app.command()
def doctor():
  """Verifies installed LLM CLIs, MCP server readiness, and security policy gates."""
  from noetic.agents.runners import available, known_agents

  console.print("[bold cyan]Running Noetic System Diagnostic & Health Check...[/bold cyan]\n")

  # 1. Check Configuration & Vault
  cfg = None
  try:
    cfg = load_config()
    console.print(f"[green][OK][/green] Vault located at: [bold]{cfg.vault}[/bold] (Owner: {cfg.owner})")
  except (Exception, SystemExit) as e:
    console.print(f"[yellow][!][/yellow] Vault configuration note: {e}")

  # 2. Check Agent CLIs
  agent_table = Table(title="Agent CLI Adapters")
  agent_table.add_column("Agent", style="cyan")
  agent_table.add_column("Installed", style="magenta")
  agent_table.add_column("Status", style="green")

  for name in known_agents(cfg.commands if cfg else None):
    is_avail = available(name, cfg.commands if cfg else None)
    status_str = "Ready" if is_avail else "Not on PATH"
    agent_table.add_row(name, "[OK]" if is_avail else "[X]", status_str)

  console.print(agent_table)

  # 3. Check MCP Server Readiness
  try:
    from noetic.mcp.server import create_mcp_server
    server = create_mcp_server()
    console.print(f"[green][OK][/green] Model Context Protocol (MCP) Server: [bold]Ready[/bold] ({server.name} v{server.version})")
  except Exception as e:
    console.print(f"[red][X][/red] MCP Server Error: {e}")

  # 4. Check Security Policy Gate
  try:
    validate_python_ast("print('Safe test string')")
    console.print("[green][OK][/green] Security Policy Gate: [bold]Active[/bold] (AST validation operational)")
  except Exception as e:
    console.print(f"[red][X][/red] Security Gate Error: {e}")

  console.print("\n[bold green]System diagnostic complete.[/bold green]")


@app.command()
def mcp(
    transport: str = typer.Option("stdio", "--transport", "-t", help="MCP transport: stdio, sse, streamable-http"),
    vault: str = typer.Option(None, "--vault", help="Path to markdown vault"),
    port: int = typer.Option(8000, "--port", "-p", help="Port for SSE/HTTP transport"),
):
  """Starts the native Model Context Protocol (MCP) server."""
  from noetic.mcp.server import create_mcp_server

  vault_path = Path(vault).resolve() if vault else None
  server = create_mcp_server(vault_path)
  if transport != "stdio":
    console.print(f"[bold cyan]Starting Noetic MCP Server (transport: {transport})...[/bold cyan]")
  if transport == "stdio":
    server.run(transport="stdio")
  elif transport == "sse":
    server.run(transport="sse", port=port)
  else:
    server.run(transport="streamable-http", port=port)


@app.command("mcp-test")
def mcp_test(
    timeout: float = typer.Option(30.0, "--timeout", min=0.001),
    config: Path = typer.Option(None, "--config", exists=True, dir_okay=False),
    vault: Path = typer.Option(None, "--vault", exists=True, file_okay=False),
):
  """Check the installed stdio server in an empty vault. Optionally check a client mapping."""
  import asyncio
  from noetic.mcp.diagnostics import probe, validate_config
  if bool(config) != bool(vault):
    raise typer.BadParameter("Pass --config and --vault together")
  try:
    if config:
      validate_config(config, vault)
    tools, resources = asyncio.run(asyncio.wait_for(probe(), timeout))
  except asyncio.TimeoutError:
    console.print("MCP stdio check timed out")
    raise typer.Exit(code=1)
  except (OSError, ValueError, RuntimeError) as exc:
    console.print(f"MCP check failed: {exc}", markup=False)
    raise typer.Exit(code=1)
  except Exception as exc:
    console.print(f"MCP session failed: {type(exc).__name__}")
    raise typer.Exit(code=1)
  console.print(f"MCP stdio OK: {tools} tools, {resources} resources")


@app.command("mcp-config")
def mcp_config(
    vault: str = typer.Option(..., "--vault", help="Vault root the MCP server should serve"),
    client: str = typer.Option("all", "--client", "-c", help="claude-desktop | claude-code | cursor | windsurf | all"),
    scope: str = typer.Option("project", "--scope", help="Cursor only: project (<vault>/.cursor) or global (~/.cursor)"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Show what would be written; change nothing"),
):
  """Adds Noetic to your AI client's MCP config (merges; never clobbers other servers)."""
  from noetic.mcp.clients import CLIENTS, write_client

  root = Path(vault).expanduser().resolve()
  if not root.is_dir():
    console.print(f"[red]Vault not found:[/red] {root}")
    raise typer.Exit(code=2)
  names = list(CLIENTS) if client == "all" else [client]
  failed = False
  for name in names:
    try:
      r = write_client(name, root, scope, dry_run)
    except ValueError as e:
      console.print(f"[red]{e}[/red]")
      raise typer.Exit(code=2)
    failed |= r.action == "error"
    typer.echo(f"{r.client:<15} {r.action:<9} {r.path}{'  ' + r.detail if r.detail else ''}")
  if failed:
    raise typer.Exit(code=1)


@app.command(context_settings={"allow_extra_args": True, "ignore_unknown_options": True, "help_option_names": []})
def install(ctx: typer.Context):
  """Installs/updates Noetic into a vault (same flags as install.py: --vault, --owner, --agents, --with-wiki ...)."""
  from noetic.installer import main as install_main

  install_main(list(ctx.args))


@app.command(context_settings={"allow_extra_args": True, "ignore_unknown_options": True, "help_option_names": []})
def run(ctx: typer.Context):
  """Runs a pipeline: `noetic run list | ingest <src> | curate <topic> | research <topic> | replicate ... | approve <file> | resume <id>`."""
  from noetic.orchestration.cli import main as pipeline_main

  sys.argv = ["noetic run", *ctx.args]
  pipeline_main()


@app.command()
def eval(
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Suppress detailed output"),
    extractor: str = typer.Option(None, "--extractor", "-e", help="module:callable to grade (default: rule-based baseline)"),
    dataset: str = typer.Option("golden", "--dataset", "-d", help="golden | heldout | path to a JSON file"),
    output: str = typer.Option(None, "--output", "-o", help="Write JSON results to this path"),
    threshold: float = typer.Option(None, "--threshold", help="F1 gate (default: built-in floor)"),
):
  """Grades an extractor (default: rule-based baseline, NOT an LLM) on a labelled dataset."""
  from noetic.evals.extractors import load_extractor
  from noetic.evals.run_evals import DATASET_PATH, F1_REGRESSION_THRESHOLD, HELDOUT_PATH, run_evaluations

  gate = F1_REGRESSION_THRESHOLD if threshold is None else threshold
  path = {"golden": DATASET_PATH, "heldout": HELDOUT_PATH}.get(dataset, dataset)
  metrics, passed = run_evaluations(
      extractor=load_extractor(extractor) if extractor else None,
      quiet=quiet, output=output, threshold=gate, dataset_path=path)
  if passed:
    console.print(f"[bold green]GATE PASSED:[/bold green] F1 {metrics['f1']:.3f} >= {gate}")
  else:
    console.print(f"[bold red]GATE FAILED:[/bold red] F1 {metrics['f1']:.3f} < {gate}")
    raise typer.Exit(code=1)


@app.command("abc-eval")
def abc_eval(
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Suppress detailed summary output"),
    output: str = typer.Option(None, "--output", "-o", help="Write JSON results to this path (default: .noetic/evals/abc_results.json)"),
    baseline: str = typer.Option(None, "--baseline", "-b", help="Path to previous abc_results.json baseline to check for regressions"),
    tolerance: float = typer.Option(0.05, "--tolerance", "-t", help="Regression tolerance delta threshold"),
    prompt_version: str = typer.Option("1.0.0", "--prompt-version", "-p", help="Prompt version identifier"),
):
  """Rerunnable A/B/C eval harness: evaluates tasks under No Framework vs Single vs Stacked [R1]."""
  from noetic.evals.abc_eval import run_abc_eval

  results, passed = run_abc_eval(
      quiet=quiet,
      output_path=output,
      baseline_path=baseline,
      tolerance=tolerance,
      prompt_version=prompt_version,
  )
  if passed:
    console.print(f"[bold green]A/B/C EVAL PASSED:[/bold green] Condition C composite {results['summary']['condition_c']['composite_score']:.3f}")
  else:
    console.print("[bold red]A/B/C EVAL REGRESSION DETECTED[/bold red]")
    raise typer.Exit(code=1)


@app.command()
def sync(
    vault: str = typer.Option(..., "--vault", help="Vault root to generate agent adapters into"),
    agents: str = typer.Option(None, "--agents", help="Comma list: claude,codex,gemini,antigravity,universal (default: the vault config, else the four main ones)"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Report what would change; write nothing"),
):
  """Generates CLAUDE.md / AGENTS.md / GEMINI.md and per-agent command files from the canonical sources."""
  from noetic.adapters.sync import sync as run_sync

  root = Path(vault).expanduser().resolve()
  if not root.is_dir():
    console.print(f"[red]Vault not found:[/red] {root}")
    raise typer.Exit(code=2)
  try:
    report = run_sync(root, [a for a in agents.split(",") if a] if agents else None, dry_run=dry_run)
  except (ValueError, FileNotFoundError) as e:
    console.print(f"[red]sync failed:[/red] {e}")
    raise typer.Exit(code=2)
  typer.echo(f"agents: {', '.join(report.agents)}{' (dry run)' if dry_run else ''}")
  for f in report.files:
    typer.echo(f"  {f.action:<9} {f.path}")
  for n in report.notes:
    typer.echo(f"  note: {n}")
  typer.echo(f"{report.summary()}")


@app.command()
def migrate(
    vault: str = typer.Option(None, "--vault", help="Vault root (default: auto-detected)"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Show what would be renamed, change nothing"),
):
  """Rename a legacy vault (taste-engine.config.json, .taste-engine/) to noetic.config.json and .noetic/."""
  from noetic.knowledge.config import find_vault
  from noetic.knowledge.migrate import migrate as run_migrate

  root = Path(vault).expanduser().resolve() if vault else find_vault()
  for line in run_migrate(root, dry_run):
    typer.echo(line)


@app.command()
def status(
    run_id: str = typer.Argument(None, help="Optional specific run ID to inspect"),
):
  """Inspects pipeline execution status and run logs."""
  cfg = load_config()
  from noetic.orchestration.cli import show_status
  show_status(cfg, run_id)
  if not run_id:
    from noetic.knowledge import repos
    typer.echo("\nREPOS\n" + repos.render_repo_telemetry(repos.load_repo_telemetry(cfg)))


@app.command()
def approve(
    file_path: str = typer.Argument(..., help="Path to pending note to approve"),
):
  """Approves a pending generated note through the human gate."""
  cfg = load_config()
  from noetic.knowledge.context import resolve_vault_path
  from noetic.gates import gate

  path = resolve_vault_path(cfg, file_path)
  if not path:
    console.print(f"[red]Not found:[/red] {file_path}")
    raise typer.Exit(code=1)
  gate.approve(path)
  console.print(f"[green]✓ Approved:[/green] {path.relative_to(cfg.vault)} → status: approved")


@app.command()
def tools():
  """List registered tools."""
  from noetic.tools import registry
  discovered = registry.discover()
  table = Table(title="Registered Tools")
  table.add_column("Tool", style="cyan")
  table.add_column("Help", style="green")
  for name in sorted(discovered.keys()):
    table.add_row(name, discovered[name].help)
  console.print(table)


@app.command()
def agents():
  """List registered agent specs and validation status."""
  from noetic.agents import spec as agent_spec
  from noetic.orchestration import registry as orch_registry
  from noetic.tools import registry as tool_registry

  tool_registry.discover()
  orch_registry.discover()
  specs = agent_spec.load_specs()

  table = Table(title="Agent Specs")
  table.add_column("Name", style="cyan")
  table.add_column("Trigger", style="magenta")
  table.add_column("Policy", style="blue")
  table.add_column("Pipeline", style="yellow")
  table.add_column("Tools", style="white")
  table.add_column("Problems", style="red")

  for name in sorted(specs.keys()):
    s = specs[name]
    problems = agent_spec.validate(s)
    prob_str = "; ".join(problems) if problems else "-"
    tools_str = ", ".join(s.tools) if s.tools else "-"
    table.add_row(s.name, s.trigger, s.policy, s.pipeline, tools_str, prob_str)

  console.print(table)


@app.command()
def agent(
    name: str = typer.Argument(..., help="Agent spec name to execute"),
    arg: list[str] = typer.Option(None, "--arg", help="Arguments as key=value"),
):
  """Run an agent spec's underlying pipeline."""
  from noetic.agents import spec as agent_spec
  from noetic.orchestration import cli as orch_cli
  from noetic.orchestration import registry as orch_registry
  from noetic.tools import registry as tool_registry

  tool_registry.discover()
  orch_registry.discover()
  specs = agent_spec.load_specs()

  if name not in specs:
    known = ", ".join(sorted(specs.keys()))
    typer.echo(f"Unknown agent '{name}'. Known agents: {known}", err=True)
    raise typer.Exit(code=2)

  s = specs[name]
  args_dict: dict[str, str] = {}
  for item in (arg or []):
    k, _, v = item.partition("=")
    args_dict[k.strip()] = v.strip()

  cfg = load_config()
  orch_cli.execute(cfg, s.pipeline, args_dict)


@app.command()
def fire(
    event: str = typer.Argument(..., help="Hook event to trigger"),
    text: str = typer.Argument("", help="Hook event payload text"),
):
  """Fire a hook event and execute matching agent specs."""
  from noetic.agents import spec as agent_spec
  from noetic.orchestration import cli as orch_cli
  from noetic.orchestration import registry as orch_registry
  from noetic.tools import registry as tool_registry

  tool_registry.discover()
  orch_registry.discover()
  specs = agent_spec.load_specs()
  matched = agent_spec.find_by_hook(specs, event)

  cfg = load_config()
  for s in matched:
    args_dict = {s.payload: text} if s.payload else {}
    orch_cli.execute(cfg, s.pipeline, args_dict)


taste_app = typer.Typer(help="Inspect and verify content against active taste rules.", no_args_is_help=True)
app.add_typer(taste_app, name="taste")


def _run_taste_check(file_path: Path):
  cfg = load_config()
  from noetic.gates import taste
  rules = taste.load(cfg)
  if not rules:
    console.print("[yellow]No active taste rules found in .noetic/taste/[/yellow]")
    return
  if not file_path.is_file():
    console.print(f"[red]File not found:[/red] {file_path}")
    raise typer.Exit(code=1)
  text = file_path.read_text(encoding="utf-8")
  viols = taste.violations(rules, text)
  if viols:
    console.print(f"[red]Taste violations found ({len(viols)}):[/red]")
    for v in viols:
      console.print(f"  ✗ {v}")
    raise typer.Exit(code=1)
  console.print(f"[green]✓ Taste check passed:[/green] {file_path.name}")


def _run_taste_show():
  cfg = load_config()
  from noetic.gates import taste
  rules = taste.load(cfg)
  if not rules:
    console.print("[yellow]No active taste rules found in .noetic/taste/[/yellow]")
    return
  console.print(f"[bold cyan]Active Taste Rules for {cfg.owner}:[/bold cyan]")
  if rules.dogmas:
    console.print("\n[bold]Dogmas:[/bold]")
    console.print(rules.dogmas)
  if rules.phrases:
    console.print(f"\n[bold]Banned phrases ({len(rules.phrases)}):[/bold]")
    for p in rules.phrases:
      console.print(f"  - {p}")
  if rules.patterns:
    console.print(f"\n[bold]Banned patterns ({len(rules.patterns)}):[/bold]")
    for pat in rules.patterns:
      console.print(f"  - `{pat.pattern}`")
  if rules.required:
    console.print(f"\n[bold]Required ({len(rules.required)}):[/bold]")
    for r in rules.required:
      console.print(f"  - {r}")


@taste_app.command("check")
def taste_check_sub(file_path: Path = typer.Argument(..., help="Path to file to check")):
  """Check a file against taste rules."""
  _run_taste_check(file_path)


@taste_app.command("show")
def taste_show_sub():
  """Show active taste rules."""
  _run_taste_show()


@app.command("taste-check")
def taste_check_cmd(file_path: Path = typer.Argument(..., help="Path to file to check")):
  """Check a file against taste rules."""
  _run_taste_check(file_path)


@app.command("taste-show")
def taste_show_cmd():
  """Show active taste rules."""
  _run_taste_show()


@app.command()
def recall(
    question: str = typer.Argument(..., help="Question to recall grounded memory for"),
    as_json: bool = typer.Option(False, "--json", help="Print raw JSON response"),
):
  """Recall grounded memory using Liminal sidecar or vault grep fallback."""
  cfg = load_config()
  from noetic.knowledge.recall import recall as run_recall
  res = run_recall(cfg, question)
  if as_json:
    typer.echo(json.dumps(res, indent=2, ensure_ascii=False))
    return
  typer.echo(f"Source: {res['source']} ({res['status']})")
  if res.get("citations"):
    typer.echo("Citations: " + ", ".join(res["citations"]))
  if res.get("note"):
    typer.echo(f"Note: {res['note']}")
  typer.echo("\n" + res.get("answer", ""))


@app.command()
def liminal():
  """Check Liminal sidecar service status and health."""
  cfg = load_config()
  from noetic.knowledge.liminal import LiminalError, client_for
  client = client_for(cfg)
  if not client:
    typer.echo("Liminal is not configured in noetic.config.json or NOETIC_LIMINAL_URL.")
    return
  try:
    h = client.health()
    typer.echo(f"Liminal at {client.base_url}: OK")
    typer.echo(f"Status: {h.get('status', 'unknown')}, Neo4j connected: {h.get('neo4j_connected', 'unknown')}")
  except LiminalError as exc:
    typer.echo(f"Liminal at {client.base_url} is unreachable or unhealthy: {exc}", err=True)
    raise typer.Exit(code=1)






# Workflows (briefing, projects, validate-thread, ...) add their own commands through the loader.
from noetic.orchestration.loader import load_workflows  # noqa: E402
from noetic.orchestration import registry as _pipeline_registry  # noqa: E402

load_workflows(app, _pipeline_registry)


if __name__ == "__main__":
  app()
