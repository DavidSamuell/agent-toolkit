# agent-toolkit

Personal, grouped agent customizations and the single entry point for setting up
my agent tools on a fresh machine, for Codex, OMP, Claude Code and Antigravity CLI (`agy`).

## Groups

### Everyday

| Group | What it does | Use it when |
| --- | --- | --- |
| `general` | `using-git-worktrees`: sets up an isolated workspace (native tools, or a git worktree fallback) before work starts.<br><br>`deep-research`: researches in one context by default and fans out to 2–5 parallel subagents only for independent tracks (workers report the facts only they found first, and may run on a cheaper model), checks key claims against primary sources and against the quoted passage, and writes a cited report with a short summary and an "Unresolved" section. Adapted from Google's [demolab](https://github.com/google-gemini/demolab/tree/main/skills/deep-research) for Claude Code, OMP and Codex. | Worktrees: you start a feature or carry out an implementation plan and don't want to disturb your current checkout.<br><br>Research: you need a broad survey, a multi-angle investigation or a thorough comparison with sources. Not for quick lookups; it spends several subagents' worth of searches. |

### Coding

| Group | What it does | Use it when |
| --- | --- | --- |
| `agent-skills` | Engineering-lifecycle skills: spec, plan, build, test, review, ship, plus critical-thinking checks (blind-spot pass, doubt-driven development) and an explain-and-quiz skill. Claude Code gets slash commands such as `/spec`, `/build`, `/review`. | You build software features and want the agent to follow a disciplined process (spec first, tests, review) instead of jumping straight to code. |
| `agy-shortcuts` | Antigravity CLI shortcuts that work like the Claude Code commands: `/as-spec`, `/as-plan`, `/as-build` (with `auto` and `experiment`), `/as-test`, `/as-review` and `/as-ship`. | You use agent-skills in `agy`. Install both groups. |
| `ui-skills` | `frontend-ui-engineering`: builds production-quality, accessible, responsive UI (component structure, state, WCAG 2.1 AA, with a bundled accessibility checklist). `extract-taste`: turns a website, image, video or app into a live canvas of its "taste" in real code (palette, fonts, type scale, signature moment, key elements) that later UI work can follow. | You build or change user-facing UI, or you want new UI to match the look of an existing site, app or design ("in the style of…"). |

### Optimisation and LLMs

| Group | What it does | Use it when |
| --- | --- | --- |
| `aae` | Agentic Algorithm Engineering: an autonomous optimisation loop on existing code. You agree the benchmark, metric, correctness checks and budget; the agent then tests one falsifiable hypothesis per experiment, keeps or discards it, and leaves one patch per accepted change plus a PDF report. Claude Code gets `/aae:aae`. | You have a measurable benchmark (running time, memory, cost, WER) and want an agent to improve an existing code base or pipeline step by step. Not for broad hyperparameter sweeps; use Optuna or similar for those. |
| `dspy` | 22 DSPy skills: designing signatures and modules, RAG and ReAct agents, evaluation, and prompt and few-shot optimizers (MIPROv2, GEPA, SIMBA, BootstrapFewShot, optimizer selection), through to fine-tuning and deployment. | Your LLM pipeline is, or can be, written in DSPy, and you want to optimise its prompts against a metric and a set of labelled examples instead of hand-tuning them. |
| `meta-harness` | `meta-harness`: [Stanford's Meta-Harness](https://github.com/stanford-iris-lab/meta-harness), where a coding agent repeatedly rewrites the code around a fixed LLM (prompts, retrieval, memory, tool logic, orchestration), reading every past version's code, scores and full traces, while a separate evaluator scores each one. Bundles Stanford's onboarding guide and starter loop.<br><br>`meta-harness-guarded`: a controlled version after [deploy.co's design](https://deploy.co/news/meta-harness-enterprise-self-improvement-long-horizon-ai-workflows). Ranks 8 ideas and builds the best 4 in parallel, with train and development gates, spending and edit limits, a check that the model and inputs it observed haven't changed, a per-round rules audit by a fresh agent, a full record, one held-out test, and a patch for you to review. | Your RAG system, agent or LLM classifier has an evaluation set, and you want an agent to improve the whole pipeline, not only its prompts. Start with `meta-harness` to learn the method or try an idea; use `meta-harness-guarded` for a pipeline that matters. For DSPy prompts use `dspy`; for ordinary code with a benchmark use `aae`. |
| `langfuse` | `langfuse`: adds tracing to an LLM app, queries traces, scores, prompts and datasets, and guides evals, judge calibration, error analysis, prompt management, dashboards and CI gates.<br><br>`migrate-to-langfuse`: a one-off move from another platform (LangSmith, Arize, Braintrust and others), interviewing you before it changes anything. | You want to see what an LLM app or agent did on each call, or run evals and manage prompts and datasets in Langfuse. Needs a Langfuse account (cloud or self-hosted). |

### Knowledge

| Group | What it does | Use it when |
| --- | --- | --- |
| `llm-wiki` | A personal LLM Wiki "second brain" in `~/wiki`, set up by its own `setup.sh` with a plugin, skills and session-sync hooks. | You want agent sessions and notes captured into one persistent knowledge base across harnesses. |

### Guardrails

These groups install hooks, not instructions: they run on every matching tool call and can block or ask before it happens.

| Group | What it does | Use it when |
| --- | --- | --- |
| `guard-pack` | [karanb192's guard-pack](https://github.com/karanb192/claude-code-hooks/tree/main/plugins/guard-pack): seven guards in one hook. Blocks reads of secret files, dangerous commands (including `curl \| sh`), deleting or skipping tests, destructive git and `gh pr merge`, edits to its own installed config, and runaway subagent spawning. | Every machine. Start in ask mode for a week (see the group notes) so false positives show up as prompts, not blocks. |
| `agent-guards` | This repository's own plugin. `repo-guard` scans a GitHub repo through the API before the agent clones or forks it, or installs skills or plugins from it (`npx skills add`, `claude`/`codex plugin marketplace add`; agent hooks, `.mcp.json`, VS Code folder-open tasks, devcontainer and npm install scripts, prompt injection and hidden characters in CLAUDE.md/AGENTS.md and rules, custom licences), asks before install, build or test commands run inside that clone, and asks before a dev server listens beyond loopback. `stop-gate` stops the agent ending its turn while the repo's `scripts/check.sh` fails. Also ships a settings baseline script. | Every machine. stop-gate only acts in repos that have a `scripts/check.sh` or `.agent-checks`; the `stop-gate-setup` skill writes one. |

### Compute

| Group | What it does | Use it when |
| --- | --- | --- |
| `spartan-hpc` | `spartan-cpu-jobs`, `spartan-gpu-jobs`: write, submit, schedule and tune Slurm jobs and job arrays on Spartan, with a duplicate-work preflight and quota checks before submitting. | You run anything on Spartan, CPU or GPU. |

### When something gets its own group

A group is the unit you choose to install. Add a new group only if:

- you would install it on some machines but not others (`spartan-hpc`), or
- it comes from another repository, since an external group points at exactly one (`aae`, `dspy`).

Otherwise add the skill to an existing group; `general` is for skills you want on every
machine. The headings above only organise this README; the installer does not know them.

### Where each group comes from

| Group | Kind | Source | Codex | OMP | Claude Code | Antigravity CLI |
| --- | --- | --- | --- | --- | --- | --- |
| `general` | local | this repository | skills | skills | skills | skills |
| `spartan-hpc` | local | this repository | skills | skills | skills | skills |
| `ui-skills` | local | this repository | skills | skills | skills | skills |
| `meta-harness` | local | this repository, bundling files from [stanford-iris-lab/meta-harness](https://github.com/stanford-iris-lab/meta-harness) | skills | skills | skills | skills |
| `agent-skills` | external | [DavidSamuell/agent-skills](https://github.com/DavidSamuell/agent-skills) | skills | plugin | plugin | skills |
| `agy-shortcuts` | external | [DavidSamuell/agent-skills](https://github.com/DavidSamuell/agent-skills/tree/main/agy-skills) | not supported | not supported | not supported | skills |
| `llm-wiki` | external | [llm-wiki-database](https://github.com/DavidSamuell/llm-wiki-database), cloned to `~/wiki` | not supported | setup script | setup script | not supported |
| `aae` | external | [CHSZLab/AgenticAlgorithmEngineering](https://github.com/CHSZLab/AgenticAlgorithmEngineering) | skills | plugin | plugin | skills |
| `dspy` | external | [OmidZamani/dspy-skills](https://github.com/OmidZamani/dspy-skills) | skills | plugin | plugin | skills |
| `langfuse` | external | [langfuse/skills](https://github.com/langfuse/skills) | skills | skills | skills | skills |
| `guard-pack` | external | [karanb192/claude-code-hooks](https://github.com/karanb192/claude-code-hooks) | plugin | not supported | plugin | not supported |
| `agent-guards` | external | this repository's [`plugins/agent-guards`](plugins/agent-guards), through its own marketplace | plugin | not supported | plugin | not supported |

Local groups ship their skills in this repository. External groups point at another
Git repository and install it per harness (see [External groups](#external-groups)).
Skills are instructions, not automatic workflow or job launchers. The two Guardrails groups are the exception: they install hooks that run on their own.

"plugin" means the harness's own plugin system installs it from the upstream
marketplace (`claude plugin …`, `omp plugin …` or `codex plugin …`), so the harness gets
everything the plugin ships: skills plus slash commands, subagents and hooks where it has
them (agent-skills' `/spec`, `/ship` and its reviewer personas). Codex installs a plugin
only when it ships a `.codex-plugin/plugin.json` (the two Guardrails groups do); otherwise
it gets the skills only. Codex runs a plugin's hooks only after you approve them in
`/hooks`, and again after every update.

Group notes:

- **Antigravity CLI**: needs `agy` 1.5.16 or newer, the first version that reads
  `~/.agents/skills` (run `agy update`). It gets skills only, not the plugins' slash
  commands, reviewer personas or hooks. Call a skill by its own name, such as
  `/spec-driven-development`, and run `/skills reload` in an open session after an install
  or update. If you also install agent-skills with `agy plugin install`, its skills load twice.
- **agent-skills**: in Claude Code and OMP, remove upstream `agent-skills@addy-agent-skills`
  first. Both plugins are named `agent-skills`, so their commands collide.
- **aae**: Codex gets the self-contained skill from upstream's
  `directory-plugin/skills/aae` (its root `skills/aae` is symlinks, which the installer
  rejects); Claude Code and OMP get the main `AAE.md` through the plugin. The PDF
  report needs Python 3 and LaTeX (`latexmk`); without them you still get the patches.
- **OMP and Claude plugins**: OMP can also load plugins installed by Claude Code if
  its `claude-plugins` source is turned on. Leave it off so OMP uses only its own
  installs and nothing loads twice.
- **general**: `deep-research` is a modified copy of Google's demolab skill
  (Apache-2.0; licence and change note are in the skill folder). It names each
  harness's general-purpose subagent instead of Gemini's; check upstream now and then
  for changes worth porting.
- **ui-skills**: `frontend-ui-engineering` moved here from the agent-skills fork, so
  it now comes with ui-skills, not agent-skills. `extract-taste` is an unmodified copy
  of [ibelick/skills](https://github.com/ibelick/skills/tree/main/skills/extract-taste)
  (MIT, upstream `aa3806d`); its `measure.mjs` needs Node 18+ and a Chromium-based
  browser, and it writes canvases into a `taste/` folder in your project.
- **guard-pack**: start with ask mode for a week, `HOOK_SAFETY_LEVEL=high` and
  `HOOK_ASK_HIGH=true` in Claude Code's environment; the agent-guards baseline script
  sets both in `~/.claude/settings.json`. Under Codex an ask is a block. Read
  `guard-pack.js` once before installing: hooks run outside the sandbox. Its `git-safety`
  guard blocks `gh pr merge` outright, so merge PRs yourself.
- **agent-guards**: needs `python3`. The group's source is this repository, which is
  also a one-plugin marketplace (`.claude-plugin/marketplace.json`), so the toolkit
  installs the plugin straight from GitHub. repo-guard reads up to 100 files per scanned
  repo through the GitHub API; it uses `GITHUB_TOKEN`, `GH_TOKEN` or `gh auth token`
  when available, since anonymous calls are capped at 60 an hour. Owners you trust go in
  `~/.config/agent-guards/trusted-owners`, one per line, and are not scanned. After you
  review a clone, run `python3 <plugin>/scripts/agent_guards.py trust <path>` in your own
  terminal; if the agent tries to run that, repo-guard asks you first. Codex turns every
  ask into a block. OMP isn't supported yet. See [plugins/agent-guards/README.md](plugins/agent-guards/README.md).
- **Settings baseline** (from agent-guards, run once per machine, not by the installer):
  `python3 plugins/agent-guards/baseline/apply_baseline.py --agent claude --agent codex --dry-run`
  shows what it would add to `~/.claude/settings.json` and `~/.codex/config.toml`; run it
  again without `--dry-run` to confirm and write. Then ask the agent to run it with
  `--verify`, which checks the guards really refuse credential reads, outside network,
  and writes to the agent's own settings. It only adds, never overwrites a value
  you set, and backs up each file. The sandbox block makes Claude Code refuse to start
  where its sandbox can't run (pass `--no-sandbox` there).
- **dspy**: the skills only teach the agent DSPy; the project still needs
  `pip install dspy`. They target DSPy 3.2.x, so check APIs against newer releases.
- **meta-harness**: a local group because upstream ships no installable skill. `SKILL.md`
  is ours; `ONBOARDING.md` and `template/` are unmodified copies (MIT, upstream `58628b7`),
  so check upstream now and then. Agents must copy `template/` into a project before
  running it, since files written in the installed copy count as drift. Its built-in
  Claude Code proposer turns permission prompts off and its Codex proposer cannot write
  files; the skill gives safer commands. Upstream calls the code lightly tested.
  `meta-harness-guarded` is our own code, written from deploy.co's public post, which
  shared no code, prompts or thresholds. It needs Git and Python 3.8+, runs in place, and
  never edits your repository. It is not a sandbox, so run real searches in a container.
- **langfuse**: installs as skill copies everywhere, because upstream ships no
  `.claude-plugin/marketplace.json` for the plugin methods to use. Don't also install
  `langfuse` from Anthropic's official marketplace, or Claude Code loads it twice. Set
  `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` and `LANGFUSE_BASE_URL` in your shell or
  the project's `.env`, never in chat. Data access goes through Langfuse's MCP server, or
  `npx @langfuse/cli` (needs Node). In Claude Code the skill pre-approves reading
  langfuse.com and the CLI's `list` and `get` commands. Its description also triggers on
  general LLM evaluation and prompt work, even in projects that don't use Langfuse.

## Install by asking an agent

Paste this into Claude Code or Oh My Pi (OMP) and replace the two placeholders.
The agent clones or updates the toolkit, shows you the plan, installs, and checks the result.

```text
Install these groups from my agent toolkit (https://github.com/DavidSamuell/agent-toolkit):
  Groups:    <GROUPS, e.g. aae, dspy — or "all">
  Harnesses: <HARNESSES, e.g. claude, codex, omp, agy>

1. If ~/agent-toolkit does not exist, clone it. It is private, so use
   `gh repo clone DavidSamuell/agent-toolkit ~/agent-toolkit` (or SSH if gh is not
   signed in). If it exists, run `git -C ~/agent-toolkit pull --ff-only`.
2. In ~/agent-toolkit, run `python3 manage.py list`. Check that every group exists
   and supports every harness I asked for; tell me about any that do not (llm-wiki
   has no Codex or Antigravity support) and leave those out.
3. Run `python3 manage.py install --group <g> ... --agent <h> ... --dry-run`
   (or `--all` for all groups), show me the plan, and wait for my OK.
4. Run the same command without --dry-run, then `python3 manage.py doctor`, and report
   what was installed for each harness.

If the installer reports a conflict, stop and tell me. Do not edit the state file or
move, overwrite or delete existing skills to get past it. At the end, tell me which
harnesses I need to restart to pick up new skills or plugins.
```

Harness names: `claude` = Claude Code, `codex` = Codex, `omp` = Oh My Pi,
`agy` = Antigravity CLI. Group names are in the tables above. For example:

```text
Install these groups from my agent toolkit (https://github.com/DavidSamuell/agent-toolkit):
  Groups:    aae, dspy
  Harnesses: claude, omp
```

followed by the numbered steps. Already-installed groups are skipped, so the same prompt
also works to add a group to a machine that already has the toolkit.
After pulling a toolkit change that switches how a group installs (as when OMP moved
from skill links to plugins), run `python3 manage.py update` to apply it.

## Fresh machine

`bootstrap.sh` checks for `git` and Python 3.8+ (including the macOS case where
`python3` is only an Xcode install stub), clones the toolkit to `~/agent-toolkit` if
needed, shows the dry-run plan, asks before installing, then runs `doctor`. The repo
is private, so use an authenticated GitHub CLI:

```bash
gh api repos/DavidSamuell/agent-toolkit/contents/bootstrap.sh \
  -H "Accept: application/vnd.github.raw" | bash -s -- --agent codex --agent omp --agent claude
```

or clone first (SSH key set up) and run it from the checkout:

```bash
git clone git@github.com:DavidSamuell/agent-toolkit.git ~/agent-toolkit
~/agent-toolkit/bootstrap.sh --agent codex --agent omp --agent claude
```

Options: `--group NAME` (repeatable; default every group), `--dir`, `--repo`, `--ref`,
and `--yes` to skip the confirmation. With no terminal to confirm on and no `--yes`,
it stops after the dry run. An existing checkout is used as it is and never pulled.

The same steps by hand:

```bash
python3 manage.py list
python3 manage.py install --all --agent codex --agent omp --agent claude --dry-run
python3 manage.py install --all --agent codex --agent omp --agent claude
python3 manage.py doctor
```

`--all` installs every group for every harness it supports, so llm-wiki is skipped for
Codex and Antigravity CLI. External groups need `git`, plus the harness CLI (`claude` / `omp`) for plugin
installs and `bash` plus the target CLI for llm-wiki's setup script. GitHub access to
the private llm-wiki repository uses your normal Git credentials.

## Install

Requires Python 3.8+ on Linux with a writable home directory; no third-party Python
packages. The harnesses have different discovery paths:

| Harness | Installed location |
| --- | --- |
| Codex | Managed copy at `~/.agents/skills/<skill>/` |
| Antigravity CLI (`agy` 1.5.16+) | The same managed copy at `~/.agents/skills/<skill>/` |
| OMP | Per-skill link at `~/.omp/agent/skills/<skill>` to the managed copy |
| Claude Code | Per-skill link at `~/.claude/skills/<skill>` to the managed copy |

```bash
git clone git@github.com:DavidSamuell/agent-toolkit.git
cd agent-toolkit
python3 manage.py list
python3 manage.py install --group general --group spartan-hpc --agent codex --agent omp --agent claude --dry-run
python3 manage.py install --group general --group spartan-hpc --agent codex --agent omp --agent claude
python3 manage.py status
python3 manage.py doctor
```

Choose only the harnesses you use; repeat `--agent` and `--group` to select several.
`install --all --agent omp` explicitly enables every currently listed group for
OMP. Repeated install is idempotent; adding selections preserves existing ones.
Installing for OMP or Claude also creates the canonical copy in Codex's discovery
path, which Antigravity CLI also reads, so both can see it even without a recorded
binding. A binding controls
ownership and retention, not isolation between harnesses sharing that directory.

For an isolated installation, add `--home /absolute/path` before or after the
subcommand. State always lives inside that home; `XDG_STATE_HOME` is deliberately
not used. Restart an existing agent session if it does not refresh its skill list.
OMP native loading can be checked with:

```bash
omp read skill://spartan-cpu-jobs
omp read skill://spartan-gpu-jobs
```

Filesystem installation does not prove that a model will select a skill on every
future prompt. The descriptions supply task-discovery triggers; invoking/loading
and automatic model selection are separate behaviors.

## External groups

Groups marked external in [the table above](#where-each-group-comes-from) work differently: their
`group.json` points at another Git repository, which the toolkit clones and installs
per harness, as skill copies, a Claude Code or OMP plugin, or the project's own setup script.
`update` brings in upstream changes when you run it (llm-wiki syncs `~/wiki` itself).
External groups run code from those repositories, so only add ones you trust.

The manifest format, install methods and how to add a new external group are in
[docs/external-groups.md](docs/external-groups.md).

## Deliberate updates

Repository sources are copied, not linked into the checkout. Moving/removing the
checkout does not break installed skill files or compatibility links.

```bash
git pull --ff-only
python3 manage.py update --dry-run
python3 manage.py update
python3 manage.py doctor
```

`git pull` alone cannot change active installed copies. `update` does not fetch this
toolkit's own checkout. It fast-forwards `ff-only` external checkouts, reruns native
steps, and updates only recorded group/harness selections. New groups require an explicit
`install`; they are not enabled by an update. Changes to the skills of an already
selected group are applied by `update`. A skill that disappears from its group
(removed upstream, or moved to another group) is not silently deleted: `update`
stops and names it. Run `python3 manage.py update --accept-removals` (add `--dry-run`
first to see what would go) to drop it; a copy another recorded binding still needs
stays. If the skill moved to another group, install that group afterwards. When a
skill moves from an external group into a local one, other commands report a name
clash until `update` has refreshed the external checkout; `update` does that first.
If a whole group is gone from the toolkit, `update` stops and names it: run
`uninstall --group <name>` for it, then install the group its skills moved to, if any.

`research` was merged into `general`. On a machine that has `research` installed, run
this once after `git pull`, listing the harnesses you use:

```bash
python3 manage.py uninstall --group research
python3 manage.py update
python3 manage.py install --group general --agent codex --agent omp --agent claude
python3 manage.py doctor
```

`status` reports selections and detects source/copy/link drift, including an external
group whose skills folder has moved or emptied upstream. `doctor` also
validates manifests and ownership records. Both return nonzero for detected drift
or invalid input; commands return zero on success. An available Git HEAD is recorded
alongside source paths and content/mode hashes; an uncommitted initial checkout has
no revision, but hashes still identify installed content.

## Uninstall and conflict recovery

```bash
# Remove only OMP's bindings and links; retain copies needed by other bindings.
python3 manage.py uninstall --group spartan-hpc --agent omp --dry-run
python3 manage.py uninstall --group spartan-hpc --agent omp

# Remove the group for all recorded harnesses.
python3 manage.py uninstall --group spartan-hpc

# Remove all recorded groups, optionally limited to a harness.
python3 manage.py uninstall --all --agent claude
```

Canonical copies are removed only when no recorded binding needs them. Unrelated
skills, agent configuration and other groups remain untouched. Uninstall removes
toolkit-owned files, including exact-match files adopted during installation; it
is not a restore-to-pre-install backup mechanism.

State: `~/.local/state/agent-toolkit/installations.json`. Do not edit it to bypass a
conflict. Ordinary conflicts are preflighted before any filesystem mutation:

- An unrelated destination is never overwritten. Move it aside yourself or choose
  a different isolated home.
- An existing skill directory is adopted only when its complete tree bytes and
  file/directory modes match the source. Exact OMP/Claude directories are then
  replaced by individual links. Links are adopted only if they already target the
  expected canonical directory.
- Modified managed copies, missing copies and replaced links block mutation. Back
  up your edits, then restore the recorded installed content/link before updating
  or uninstalling. If retaining changes, migrate them into the repository only
  after restoring the installed baseline; explicit `update` then applies them.
- Source symlinks, unsafe names and symlinked destination parents are rejected.
  The installer never follows these into unrelated storage.

All destinations are preflighted; mutations are serialized using a persistent
`install.lock` in the state directory. Staged copies are checked against planned
hashes. Caught write/rename failures roll back installed assets and state. The
lock/control directories may remain after a runtime failure; dry-runs and ordinary
preflight failures create nothing. Transactions are not a crash-recovery journal:
process termination, machine failure or external edits racing the installer require
inspection before retrying. Do not run external edits during installation.

## Repository layout and extension boundary

```text
toolkit.json                    Explicit group catalog and schema version
bootstrap.sh                    Fresh-machine entry point (prerequisites, clone, confirm, install)
manage.py                       Stdlib installer CLI
groups/general/group.json       Group description and explicit skill names
groups/general/skills/
  deep-research/SKILL.md, LICENSE
  using-git-worktrees/SKILL.md
groups/spartan-hpc/group.json   Group description and explicit skill names
groups/spartan-hpc/skills/
  spartan-cpu-jobs/SKILL.md
  spartan-gpu-jobs/SKILL.md
groups/ui-skills/group.json     Group description and explicit skill names
groups/ui-skills/skills/
  frontend-ui-engineering/SKILL.md, LICENSE, references/
  extract-taste/SKILL.md, LICENSE, measure.mjs, canvas/
groups/meta-harness/group.json  Group description and explicit skill names
groups/meta-harness/skills/
  meta-harness/SKILL.md, LICENSE, ONBOARDING.md, template/
  meta-harness-guarded/SKILL.md, guarded_search.py, demo/
groups/agent-skills/group.json  External: agent-skills fork (skills + Claude plugin)
groups/agy-shortcuts/group.json External: agy shortcuts generated in the agent-skills fork
groups/llm-wiki/group.json      External: llm-wiki via its setup.sh
groups/aae/group.json           External: Agentic Algorithm Engineering (skill + Claude plugin)
groups/dspy/group.json          External: DSPy skills (skills + Claude plugin)
groups/langfuse/group.json      External: Langfuse skills (skills on every harness)
groups/guard-pack/group.json    External: guard-pack hooks (Claude Code and Codex plugin)
groups/agent-guards/group.json  External: this repository's agent-guards plugin
.claude-plugin/marketplace.json This repository as a marketplace with one plugin, agent-guards
plugins/agent-guards/           repo-guard and stop-gate hooks, stop-gate-setup skill, baseline/
docs/external-groups.md         External group manifest reference and how to add one
tests/test_installation.py       Isolated behavior and rollback tests
tests/test_external_groups.py    External checkouts, plugin and script methods (offline)
tests/test_bootstrap.py          bootstrap.sh clone, confirmation and selection (offline)
tests/test_agent_guards.py       repo-guard, stop-gate and the baseline script (offline)
tests/test_meta_harness.py       meta-harness starter loop, run from a copy (offline)
tests/test_guarded_search.py     meta-harness-guarded demo, gates, limits and tampering (offline)
```

To add a skills group, create `groups/<group>/group.json`, put its skill directories
under `skills/`, and add the group name to `toolkit.json`. Skill names must be globally
unique. Each group currently accepts only `name`, `description`, and `skills`.
Skill directories may contain supporting files and executable helpers; installation
does not run those helpers.

To add an external group, see [docs/external-groups.md](docs/external-groups.md#adding-an-external-group).

Local groups still ship no commands or hooks; hooks ship as plugins through external
groups (the Guardrails groups). Future
native assets belong under `groups/<group>/commands/<harness>/` and
`groups/<group>/hooks/<harness>/`, with real harness-specific adapters and a versioned
manifest extension. The current installer rejects these assets/manifest keys rather
than silently skipping them or pretending a universal hook format exists. Hook
installation must require explicit opt-in and ownership-aware merge/restore of its
own configuration entries; the installer itself writes no hook configuration and changes
no agent config outside the harnesses' own plugin commands.

## Verification

```bash
uv run --no-project --python python3 python -m unittest discover -s tests -v
```

Tests use synthetic repositories and temporary homes; they never submit Slurm jobs
or alter real agent configuration. Coverage includes group selection, explicit
updates, exact adoption, preflight conflicts, local modifications, shared retention,
unsafe paths, diagnostics and rollback of an existing installation. The CLI lifecycle
has also been exercised with the real Spartan skill files in an isolated home,
including source changes, checkout-source removal, and selective/full uninstall.

Discovery references: [Codex skills](https://developers.openai.com/codex/skills),
[Antigravity skills](https://antigravity.google/docs/skills/),
[Claude Code skills](https://code.claude.com/docs/en/skills). Spartan primary sources
are linked in each skill.
