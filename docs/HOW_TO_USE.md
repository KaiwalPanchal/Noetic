# How to use Noetic

A practical guide: install it, connect your AI tools, and use it day to day. For the ideas behind it, read the [README](../README.md) and [PHILOSOPHY](../PHILOSOPHY.md). For internals, read [ARCHITECTURE](../ARCHITECTURE.md).

## What you get

Noetic installs into a folder of markdown notes (an Obsidian vault or any folder) and gives you:

| Piece | What it does |
|---|---|
| **Slash commands** | `/ingest`, `/apply`, `/curate`, `/research`, `/draft`, `/ship`, `/journey` for Claude Code, Gemini CLI, Codex and Antigravity. They are generated from one source, so every tool behaves the same. |
| **`noetic` CLI** | Install, sync, run pipelines, brief, check repos, triage your inbox, delegate work. |
| **MCP server** | Lets Claude Desktop, Claude Code, Cursor and Windsurf read your focus, projects and taste rules. |
| **Human gate** | Everything the machine writes lands as `status: pending_review`. You approve it. Nothing is posted or published for you. |

## 1. Install

You need Python 3.10+ and either [uv](https://docs.astral.sh/uv/) or pipx.

```bash
# macOS / Linux
curl -sSL https://raw.githubusercontent.com/KaiwalPanchal/Noetic/main/install.sh | bash -s -- --vault ~/my-vault

# Windows PowerShell
irm https://raw.githubusercontent.com/KaiwalPanchal/Noetic/main/install.ps1 | iex

# Any OS, nothing installed globally
uvx --from noetic-cli noetic install --vault /path/to/vault
```

Until the package is on PyPI, install from a checkout instead: `pip install -e .` then `noetic install --vault /path/to/vault`.

Useful flags (all optional):

| Flag | Meaning |
|---|---|
| `--owner "Ada"` | Your name, used on AI-written notes |
| `--agents claude,gemini` | Which tools get generated files. Default: claude, codex, gemini, antigravity. The choice is remembered. |
| `--with-wiki` | Also create the generic Noetic wiki (focus, projects, log). Never overwrites existing files. |
| `--engine-dir`, `--frameworks-dir`, `--twitter-dir`, `--wiki-dir` (alias: `--overmind-dir`) | Rename the folders Noetic uses |

Running the installer again is safe. It updates Noetic's own files and never touches your notes or the text you wrote in `CLAUDE.md` outside the marked block.

After installing:

1. Open `<vault>/taste-engine/interests.md` and write what you care about. Everything is curated against this.
2. Run `noetic doctor` to see which agent CLIs (claude, codex, agy, gemini) are found.

## 2. Connect your AI tools (MCP)

```bash
noetic mcp-config --vault /path/to/vault                  # every supported client
noetic mcp-config --vault /path/to/vault --client cursor  # one client
noetic mcp-config --vault /path/to/vault --dry-run        # preview only
```

Clients: `claude-desktop`, `claude-code`, `cursor` (`--scope global` for `~/.cursor`), `windsurf`. The command adds one `noetic` entry to each client's config and leaves everything else alone. If a config file is not valid JSON it is left untouched and reported. Restart the client afterwards.

What the client can then use:

- Resources: `noetic://briefing`, `noetic://projects`, `noetic://stances`, `noetic://frameworks`, `noetic://status`
- Tools: `get_briefing`, `list_projects`, `get_active_stances`, `inspect_code_safety`, `validate_thread`

The private profile folder is never exposed.

## 3. Everyday use

### Turn something you read into a framework

In Claude Code (or Gemini CLI, Codex, Antigravity), from the vault:

```
/ingest Steal Like an Artist
/ingest https://example.com/essay
/apply steal-like-an-artist  <your situation>
```

`/ingest` extracts how the author thinks into `frameworks/`. `/apply` uses a framework on your problem, for example to write a build brief for a coding agent.

### Curate and write

```
/curate agent memory          # what is worth your attention on a topic
/research temporal graphs     # sourced research with checked links
/draft <curation note>        # a thread draft (never posted for you)
/journey Shipped the pipeline # build-in-public log entry
/ship                         # validate and stage a draft in Twitter/ready/
```

You post by hand. Noetic never posts anywhere.

### Run the same jobs from the terminal

Pipelines run fixed steps and can route steps to different agents:

```bash
noetic run list                          # pipelines, agents, routing
noetic run ingest "Make it stick.md"
noetic run curate "agent memory"
noetic run research "temporal knowledge graphs" --agent agy
noetic run status                        # recent runs
noetic run resume <run-id>               # continue a failed run; finished steps are reused
```

### Review and approve

Machine output is `status: pending_review`. Read it, then:

```bash
noetic approve "frameworks/steal-like-an-artist.md"
noetic run reject "<file>" --reason "too generic"
```

`curated` is always your call. Noetic never marks anything curated for you.

### Briefing and projects

```bash
noetic briefing            # what is next, what is blocked, what is stale (no LLM needed)
noetic briefing --narrate  # same, written up by an agent
noetic projects            # project registry from <overmind>/wiki/projects
noetic repos               # live git status of every project that has a `repo:` field
noetic status              # recent runs plus the repo table
```

A project is a markdown file in `wiki/projects/` with front matter: `name`, `status` (active, blocked, parked...), `goal`, `competency`, `next_action`, `last_touched`, and optionally `repo` (absolute path, or relative to the vault), `gate`, `test`.

### Inbox librarian

```bash
noetic librarian --vault /path/to/vault           # runs at most once per 24h; --force to rerun
noetic librarian --vault /path/to/vault --schedule  # prints the Task Scheduler / cron line to paste
```

It reads `inbox/`, flags empty and duplicate notes, suggests `[[links]]` to existing notes, and writes a digest marked `pending_review`. It never moves, edits or deletes anything, and it installs no scheduled task itself.

### Delegate work to an agent

```bash
noetic delegate my-project "add input validation to the signup form" --test "pytest -q"
```

What happens: Noetic finds the project's repo, refuses if the working tree is dirty, creates a separate worktree under `.noetic/worktrees/<run-id>` with a branch named `noetic/<project>-<task>-<id>`, runs an agent there, runs your test command, and feeds failures back (up to `--max-iterations`, default 3). It never commits or pushes. Review the uncommitted diff in the reported worktree, then manage the branch and worktree yourself. The result is appended to `wiki/log/YYYY-MM.md`.

### Focus defense & Sensei

Track your active commitment and prevent context switching:

```bash
noetic focus "finish the API documentation"  # set or inspect current commitment
noetic focus done                           # mark commitment complete
noetic park "idea for a new CLI command"    # safely park tangents in ideas/PARKED.md
noetic run think "should I refactor auth?"  # evaluates thought against active focus
noetic fire off-focus "browsing hackernews" # triggers off-focus hooks
```

`noetic run think` classifies thoughts against your active commitment in `wiki/focus.md`. If it detects drift or a tangent, it parks the thought and redirects you to your goal.

### Enforcing taste rules

Define your editorial and stylistic standards in `.noetic/taste/`:
- `.noetic/taste/anti-patterns.md`:
  - `## Banned phrases`: case-insensitive forbidden strings (e.g. `game-changer`, `delve into`).
  - `## Banned patterns`: regex patterns in backticks (e.g. ``- `\bseamless(ly)?\b` ``).
  - `## Required`: substrings that must appear in the output.
- `.noetic/taste/dogmas.md`: convictions prepended to generation prompts.

Inspect and verify rules:
```bash
noetic taste show                   # view active dogmas and banned patterns
noetic taste check path/to/draft.md # test a file against taste rules (exit 1 if violations)
```
During pipeline execution, `agent_step` rejects generic filler automatically, retrying once with exact JSONPath locations.

### Local graph memory (experimental)

This is an opt-in, local index of evidence-backed claims from Markdown notes. It is separate from the Liminal sidecar and is not queried by `noetic recall`.

```bash
# Select a non-private note; its contents go to the configured agent provider.
noetic graph-ingest "inbox/example.md" --vault /path/to/vault

# Search labels, then copy a returned node ID into the next commands.
noetic graph-search "Asha" --vault /path/to/vault
noetic graph-neighbors "<node-id>" --vault /path/to/vault --hops 2
noetic graph-related "<node-id>" --vault /path/to/vault

# Remove this source's indexed claims (use the source ID shown during ingest).
noetic graph-forget "inbox/example.md" --vault /path/to/vault
```

`graph-ingest` accepts non-empty Markdown notes inside the vault, up to 40,000 characters. It rejects configured private paths before calling the agent. It asks the agent to identify entities, actions, goals, methods and explicitly supported motives, and to provide exact source quotations for nodes and relationships. An `inferred` label signals interpretation; a matching quotation does not prove that interpretation is correct.

Search is a case-insensitive substring match on node labels. Neighbors traverse existing edges in either direction, with zero to three hops. Related candidates have the same type and case-insensitive label in another source; they are suggestions, not confirmed identities. Re-ingesting a changed source replaces that source's claims. Deleting a note or changing privacy settings does not automatically remove its existing claims: use `graph-forget`. The database stores claims, quotations and source hashes in `.noetic/graph-memory.sqlite3` (or the legacy state directory where applicable); run logs can separately retain extraction results and are not removed by `graph-forget`.

Automatic cross-source pattern discovery, semantic search and integration with `noetic recall` are not implemented. See [graph-memory-design.md](graph-memory-design.md) for the intended model and limits.

### Grounded memory recall with Liminal

Connect to an optional Liminal sidecar instance (`http://localhost:8000`) for graph-based associative memory:
```bash
noetic liminal                           # inspect Liminal sidecar health
noetic recall "how does auth work here?" # query grounded memory with cited nodes
noetic librarian --liminal               # opt-in ingest of inbox notes into Liminal
```
If Liminal is unconfigured or offline, `noetic recall` falls back to privacy-aware vault text search (`status: UNGROUNDED`). If Liminal refuses a query due to insufficient context, the refusal is preserved without hallucination.

### Migrating an existing vault

If you used earlier versions of the engine with legacy config or folder names:
```bash
noetic migrate --vault /path/to/vault            # executes safe rename
noetic migrate --vault /path/to/vault --dry-run  # preview renames
```
This renames config and state folders to `noetic.config.json` and `.noetic/`. It renames only and never modifies or deletes note contents.

## 4. Keeping agent files in sync

`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `.claude/commands/`, `.gemini/commands/` and `.agent/skills/` are generated. Do not edit the marked sections by hand. Regenerate with:

```bash
noetic sync --vault /path/to/vault               # all recorded agents
noetic sync --vault /path/to/vault --dry-run     # show what would change
noetic sync --vault /path/to/vault --agents claude,gemini
```

Text you wrote outside the marked block, and command files you wrote yourself, are preserved.

## 5. Configuration

`<vault>/noetic.config.json`:

```json
{
  "owner": "Ada",
  "agent": "Claude Code",
  "x_char_limit": 280,
  "paths": { "engine": ".noetic", "frameworks": "frameworks", "twitter": "Twitter", "wiki": "OverMind" },
  "adapters": ["claude", "gemini"],
  "agents": ["claude", "codex", "agy"],
  "steps": { "research": "agy", "build": "codex" },
  "models": { "claude": "sonnet" },
  "liminal": { "url": "http://localhost:8000", "timeout": 10 },
  "private_paths": ["Journal", "Finance"]
}
```

- `agents` is the ordered list tried for every step; the next one is used when an agent is missing, out of quota or not logged in.
- `steps` pins a step to a specific agent.
- `liminal` optionally connects to a Liminal sidecar for grounded memory.
- `private_paths` folders are never read as context.
- Set `NOETIC_VAULT` (or legacy `TASTE_ENGINE_VAULT`) to point the CLI at a vault from anywhere.

## 6. Troubleshooting

| Symptom | Fix |
|---|---|
| `Could not find noetic.config.json` | Run `noetic install --vault ...` first, run from inside the vault, or set `NOETIC_VAULT`. |
| `doctor` shows an agent as not installed | Install that CLI, or remove it from `agents` in the config. At least one is needed for LLM steps. |
| Pipeline run failed | Read the error code, fix the cause, then `noetic run resume <run-id>`. |
| `DIRTY_WORKTREE` from `delegate` | Commit or stash the target repo's changes first. |
| MCP client does not show Noetic | Restart the client; check the file `mcp-config` printed; make sure `noetic-mcp` or `uvx` is on that client's PATH. |
| `mcp-config` reports an error for a client | That config file is not valid JSON. Fix or delete it, then rerun. |

## 7. Rules Noetic keeps

- It never posts to X/Twitter or any external service.
- AI-written notes carry `author: ai-agent` and start as `pending_review`.
- Private folders and the private profile are never read or quoted.
- Agent steps report what they could not do under "Agent notes" instead of improvising.
- Work in other repos happens on a new branch and is never committed or pushed.
