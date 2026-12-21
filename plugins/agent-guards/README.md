# agent-guards

Two hooks for Claude Code and Codex, a setup skill, and a settings baseline. Everything is one standard-library Python script, `scripts/agent_guards.py`, so the only requirement is `python3`.

Install it through the toolkit's `agent-guards` group:

```bash
python3 manage.py install --group agent-guards --agent claude --agent codex
```

In Codex, open `/hooks` afterwards and approve agent-guards. Codex skips unapproved hooks, and asks again after every update.

## repo-guard (PreToolUse on Bash)

**Before a clone or fork.** When the agent runs `git clone`, `git submodule add`, `gh repo clone` or `gh repo fork --clone` on a GitHub repository, repo-guard reads the repository through the GitHub API first, without cloning it, and looks at the files that run code or steer an agent as soon as the repo is opened:

| Looks at | Asks you (review) | Blocks (signs of an attack) |
| --- | --- | --- |
| `.claude/settings*.json`, `.claude/hooks/`, `.codex/`, `.gemini/settings.json`, `.cursor/mcp.json` | agent hooks, `apiKeyHelper`/`statusLine` commands, MCP servers | a hook that downloads and runs code, or touches credential files or tokens |
| `.mcp.json` | local MCP server commands | the same |
| `.vscode/tasks.json`, `.devcontainer`, `.envrc`, `.pre-commit-config.yaml` | folder-open tasks, devcontainer lifecycle commands, direnv and pre-commit | the same |
| `package.json` | `preinstall`/`install`/`postinstall`/`prepare` scripts | an install script that fetches or evals code |
| CLAUDE.md, AGENTS.md, GEMINI.md, `.cursor/rules/`, `.claude/commands`, agents and skills, Copilot instructions | instructions to download and run code | "ignore previous instructions", hiding actions from the user, pointing at credentials, invisible or direction-changing characters |
| `LICENSE` | a custom licence that names Anthropic or AI use (for example MITNC) | |

A clean repo is allowed, with a note to the agent that its files are untrusted data. A repo with review findings gets an ask with the findings listed. A repo with attack signs is blocked. Repos not on GitHub can't be scanned, so they get an ask. If the API can't be reached, or the repo is private and no token is available, you get an ask too.

**After a clone.** repo-guard remembers where it cloned the repo (for 30 days) and asks before install, build, test or script commands run inside that folder: `npm install`, `pip install`, `make`, `./configure`, `cargo build`, `pytest`, `docker compose`, `./run.sh` and similar. Once you have reviewed the code, mark it trusted from your own terminal:

```bash
python3 ~/.claude/plugins/.../agent-guards/scripts/agent_guards.py trust ~/src/that-repo
```

If the agent tries to run `trust` itself, repo-guard asks you first.

**Dev servers.** It asks before a dev server listens on every network interface (`vite --host`, `--host 0.0.0.0`, `python -m http.server` without `--bind 127.0.0.1`, and similar). Exposed dev servers have been used to steal Claude Code and Codex logins.

**Settings.**

- `~/.config/agent-guards/trusted-owners`: GitHub owners not scanned, one per line (your own account, your organisation). `AGENT_GUARDS_TRUSTED_OWNERS=a,b` works too.
- A token makes scans reliable: repo-guard uses `AGENT_GUARDS_GITHUB_TOKEN`, `GITHUB_TOKEN`, `GH_TOKEN` or `gh auth token`. Anonymous API calls are limited to 60 an hour, and one scan can use up to 42.
- Scans are cached by commit in `~/.local/state/agent-guards/scans/`.
- `python3 scripts/agent_guards.py scan owner/repo` prints the verdict without the agent.

**Limits.** It reads a command's text, so a clone hidden inside a script, an alias or a variable gets past it. It reads at most 40 relevant files per repo. It is a tripwire, not a sandbox: pair it with guard-pack and the settings baseline below.

## stop-gate (Stop)

When the agent tries to end its turn, stop-gate checks whether this session changed anything in the git repo (a `SessionStart` hook records where it started). If so, and the repo has `scripts/check.sh` or a `.agent-checks` file (one command per line), it runs the check. If the check fails, the agent gets the last 60 lines of output and is sent back to fix it. After three failed tries it lets the turn end and tells the agent to report the failure to you.

- Repos with neither file are never checked, so it is safe on every machine.
- The `stop-gate-setup` skill writes `scripts/check.sh` for a repo and the deny rules that stop the agent editing it. It is user-invoked only: ask for it by name.
- `STOP_GATE_TIMEOUT` (seconds, default 300) limits the check. `STOP_GATE_DISABLE=1` turns the gate off for a session.

## Settings baseline

`baseline/apply_baseline.py` merges a user-level baseline into `~/.claude/settings.json` and `~/.codex/config.toml`. It shows a diff, asks before writing, backs each file up, only adds, and never overwrites a value you set.

```bash
python3 baseline/apply_baseline.py --agent claude --agent codex --dry-run
python3 baseline/apply_baseline.py --agent claude --agent codex
```

Claude Code gets Read deny rules for credential files and `.env` files, Edit deny rules for its own settings, Codex's config and agent-guards' state, a strict sandbox (`--no-sandbox` skips it; with it, Claude Code won't start where the sandbox can't run), an `autoMode.hard_deny` line against running code from a fresh clone, and guard-pack's ask-mode variables (`--no-guard-pack-env` skips them). Codex gets `sandbox_mode = "workspace-write"` with network access off.

It is user-level on purpose: threads started from a Claude Code Projects coordinator don't read a repository's `.claude/settings.json`.

## Sources

- [AI Hulud: a worm that hides in agent config files](https://www.air.security/blog-posts/ai-hulud)
- [Vite dev-server backdoor stealing agent logins](https://www.lupovis.io/blog/vite-sw-rpc-backdoor-claude-codex-antigravity)
- [Rethinking Claude Code best practices](https://claude.dev/blog/rethinking-claude-code-best-practices/) (deny rules, sandbox, Stop hook)
- [Codex hooks](https://developers.openai.com/codex/hooks)
