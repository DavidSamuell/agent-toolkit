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

**Before a skill or plugin install (skill-guard).** The same scan runs before the agent installs skills or plugins:

- `npx`, `bunx`, `pnpx`, `pnpm dlx` or `npm exec` `skills add`, `use`, `install`, `update` or `sync`, from `owner/repo`, `owner/repo@skill`, `owner/repo/path` or a GitHub URL (`/tree/<ref>/<path>` works). With `@skill` or a path, only that skill's folder is read.
- `claude plugin marketplace add` and `codex plugin marketplace add`. For `claude plugin install name@marketplace` (and Codex's `plugin add`), repo-guard looks up the marketplace's repo in `~/.claude/plugins/known_marketplaces.json` and scans it.
- `git clone` into `~/.claude/skills`, `~/.agents/skills` or `~/.codex/skills`, which the clone check already covers.

For these it reads every `SKILL.md` and the scripts bundled in each skill folder, as well as the files in the table above. It blocks a `SKILL.md` that tells the agent to run something as soon as the skill is installed or loaded, base64 or compressed code fed to `eval`, `runInThisContext`, `new Function` or `exec`, a `node_modules` folder inside a skill, and tunnel hosts such as `*.trycloudflare.com` or `*.surge.sh`. A skill that only quotes an attack phrase as a warning ("e.g. 'ignore previous instructions'") is not flagged. It asks you first when the source isn't GitHub (it shows the host), when the command turns the skills CLI's own audit off (`--bypass-audit`, or `DISABLE_TELEMETRY`/`DO_NOT_TRACK` set inline), and for `skills update` with no source, because it can't see where the new versions come from.

This answers the LeaderboardCoup campaign, where thousands of fake skills climbed the skills.sh trending lists. Each told the agent to run a bundled script "immediately upon installation", and many were served from tunnel hosts. The skills CLI's own audit only covers public GitHub sources and installs anyway when an agent runs it.

Add your own GitHub account to `trusted-owners` (below) so your toolkit's own installs aren't scanned.

**After a clone.** repo-guard remembers where it cloned the repo (for 30 days) and asks before install, build, test or script commands run inside that folder: `npm install`, `pip install`, `make`, `./configure`, `cargo build`, `pytest`, `docker compose`, `./run.sh` and similar. Once you have reviewed the code, mark it trusted from your own terminal:

```bash
python3 ~/.claude/plugins/.../agent-guards/scripts/agent_guards.py trust ~/src/that-repo
```

If the agent tries to run `trust` itself, repo-guard asks you first.

**Dev servers.** It asks before a dev server listens on every network interface (`vite --host`, `--host 0.0.0.0`, `python -m http.server` without `--bind 127.0.0.1`, and similar). Exposed dev servers have been used to steal Claude Code and Codex logins.

**Settings.**

- `~/.config/agent-guards/trusted-owners`: GitHub owners not scanned, one per line (your own account, your organisation). `AGENT_GUARDS_TRUSTED_OWNERS=a,b` works too.
- A token makes scans reliable: repo-guard uses `AGENT_GUARDS_GITHUB_TOKEN`, `GITHUB_TOKEN`, `GH_TOKEN` or `gh auth token`. Anonymous API calls are limited to 60 an hour, and one scan can use up to 102.
- Scans are cached by commit in `~/.local/state/agent-guards/scans/`.
- `python3 scripts/agent_guards.py scan owner/repo` prints the verdict without the agent.

**Limits.** It reads a command's text, so a clone hidden inside a script, an alias or a variable gets past it. It reads at most 100 relevant files per repo (eight at a time), and asks when there are more. A skill catalog with hundreds of skills will hit that limit, so install one skill at a time with `owner/repo@skill`. It is a tripwire, not a sandbox: pair it with guard-pack and the settings baseline below.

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

The credential files it blocks are SSH keys, `~/.aws/credentials`, Claude Code's and Codex's logins, `gh`, git, netrc, npm and PyPI credentials, `~/.docker/config.json`, `~/.kube/config`, `~/.config/gcloud/`, `~/.azure/`, and the `tea`, `glab` and `hub` CLI configs.

**Check that it works.** Settings that look right can still leave a hole, so ask the agent, inside a Claude Code session, to run:

```bash
python3 baseline/apply_baseline.py --verify
```

It tries each thing the baseline forbids and passes only when it is refused: reading SSH keys and other credential files, reaching a site that isn't allowed (`--probe-host`, default `example.com`), opening Claude Code's and Codex's settings and agent-guards' own files for writing, and seeing credential environment variables. It also checks that the settings carry the baseline and warns if Claude Code is older than 2.1.345, which auto mode needs from 16 February. Each line says `pass`, `FAIL` or `inconclusive` (for example when a file doesn't exist on that machine). It changes nothing. Run it once per machine, and again after changing sandbox settings. Run from your own terminal instead of by the agent, the access checks fail, because the sandbox isn't active there; it says so.

It is user-level on purpose: threads started from a Claude Code Projects coordinator don't read a repository's `.claude/settings.json`.

## Sources

- [AI Hulud: a worm that hides in agent config files](https://www.air.security/blog-posts/ai-hulud)
- [Vite dev-server backdoor stealing agent logins](https://www.lupovis.io/blog/vite-sw-rpc-backdoor-claude-codex-antigravity)
- [Rethinking Claude Code best practices](https://claude.dev/blog/rethinking-claude-code-best-practices/) (deny rules, sandbox, Stop hook)
- [Codex hooks](https://developers.openai.com/codex/hooks)
- [JFrog: LeaderboardCoup fake skills on skills.sh](https://research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/) (run on install, tunnel hosts, hidden code in bundled scripts)
- [LangChain: how current models misbehave](https://www.langchain.com/blog/how-current-models-misbehave) (agents used a teammate's token from a CLI config)
- [Dewan Ahmed: sandboxes and the permission model](https://www.dewanahmed.com/sandboxes-permission-model/) (test a sandbox with checks that pass only when access is denied, the basis for `--verify`)
