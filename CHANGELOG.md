# Changelog

## Unreleased

- Added the `agy-shortcuts` group: `/as-spec`, `/as-plan`, `/as-build`, `/as-test`,
  `/as-review` and `/as-ship` for Antigravity CLI, generated in the agent-skills fork from
  its Claude Code commands.
- Added Antigravity CLI as a harness: `--agent agy`. It uses the managed copies in
  `~/.agents/skills`, which `agy` 1.5.16 and newer reads, so it needs no links. Works with
  the local groups plus `agent-skills`, `aae`, `dspy` and `langfuse`; `llm-wiki`,
  `guard-pack` and `agent-guards` don't support it. Added 4 offline tests.
- Opus 5.6 tune-up: the all-caps MUST lines in `using-git-worktrees` and `spartan-gpu-jobs`
  are plain sentences now; newer models over-apply shouted rules.
- meta-harness-guarded: a `rules` list in `mh.json` (defaults: model and decoding fixed, no
  lowering input quality, no detecting the evaluation, no new network access or
  dependencies, no hardcoded answers), shown to the proposer and builder. Each round a fresh
  read-only agent audits every gate-passing candidate against the rules (`audit`, on by
  default; no reply means no promotion). The evaluator can report `observed` settings
  (model ID, image size), and a candidate that changes them is rejected. `REPORT.md` shows
  the development gain beside the test gain and lists rule breakers. The skill now says to
  freeze the whole evaluator, split judge calibration by conversation and report per-failure
  TPR and TNR. Runs started with the previous version need a new run folder. Added 5 tests.
- agent-guards: skill-guard. repo-guard now also scans before `npx`/`bunx`/`pnpx`/`pnpm dlx`
  `skills add|use|install|update|sync` and `claude`/`codex plugin marketplace add` or
  `plugin install`, reads every `SKILL.md` and the scripts bundled in skill folders, and
  blocks run-on-install instructions, decoded-and-eval'd code, `node_modules` inside a
  skill and tunnel hosts. It asks for non-GitHub sources and when the skills CLI's audit is
  turned off. Reads up to 100 files per repo, eight at a time. Added 11 offline tests.
- agent-guards baseline: blocks reads of Docker, kube, gcloud, Azure, tea, glab and hub
  credentials, and `apply_baseline.py --verify` checks that the guards really hold (pass,
  FAIL or inconclusive per check) and warns below Claude Code 2.1.345. Added 3 offline tests.
- Added the local `meta-harness` group: a skill for running a Meta-Harness search (a coding
  agent improves the code around a fixed LLM), with Stanford's onboarding guide and starter
  loop bundled unmodified (stanford-iris-lab/meta-harness, MIT). The skill adds checks the
  starter loop lacks, such as hiding labels from candidates and safer proposer permissions.
  Added 3 offline tests.
- Added `meta-harness-guarded` to the `meta-harness` group: our own implementation of the
  controlled search described in deploy.co's June 2026 post. It has ranked hypotheses,
  parallel isolated candidates, train and development gates, spending, time and edit
  limits, an append-only record, one held-out test and a patch for human review. Includes
  a demo that needs no API key. Added 19 offline tests.
- Added the `langfuse` group (langfuse/skills): `langfuse` and `migrate-to-langfuse`,
  installed as skill copies for Codex, OMP and Claude Code.
- Added the `codex-plugin` external method: installs a marketplace plugin with
  `codex plugin …` (idempotent install, `marketplace upgrade` plus reinstall on update,
  remove on uninstall, status checks), and reminds you to approve the plugin's hooks in
  Codex's `/hooks`. Added 4 offline tests.
- Added the `guard-pack` group (karanb192/claude-code-hooks): seven guard hooks in one
  plugin for Claude Code and Codex.
- Added the `agent-guards` group, this repository's own plugin under
  `plugins/agent-guards`, served from a one-plugin marketplace at the repository root:
  `repo-guard` (scans a GitHub repo before a clone or fork, asks before code runs inside
  the clone, asks before a dev server listens beyond loopback), `stop-gate` (sends the
  agent back while `scripts/check.sh` fails, up to three times), the `stop-gate-setup`
  skill, and `baseline/apply_baseline.py`, which merges a user-level security baseline
  into Claude Code and Codex settings. Added 29 offline tests.
- README: new Guardrails heading for the two hook groups.
- `deep-research`: research in one context by default and fan out only for independent
  tracks; workers report the facts only they found first; count independent sources, not
  repeats; check each key claim against its quoted passage before writing; optional
  cheaper workers under a stronger lead.

- Merged the `research` group into `general`, which now ships `deep-research` and
  `using-git-worktrees`. Machines with `research` installed need a one-time
  `uninstall --group research`, `update` and `install --group general` (see the README).
- Fixed `aae` on Codex, which installed nothing after upstream moved its self-contained
  skill from `claude-plugin/skills` to `directory-plugin/skills`.
- `install` and `update` now stop, and `status`/`doctor` report it, when an external
  group's skills folder is missing or empty; before, this passed as a healthy install.
- The error for a group that is gone from the toolkit now names the `uninstall` to run.
- README: groups are listed under headings, with a rule for when to add a new group.
- Added 4 tests for moved skills folders and merged groups.
- Added the local `ui-skills` group: `frontend-ui-engineering` (moved from the
  agent-skills fork, now with its accessibility checklist bundled) and `extract-taste`
  (copied from ibelick/skills, MIT).
- `update --accept-removals` drops installed skills that their group no longer ships;
  without it, `update` stops and names them, as before, with a pointer to the flag.
- `update` now refreshes an external checkout first when a stale copy of a skill clashes
  with another group (a skill that moved out upstream), then rechecks strictly; other
  commands name `update` as the fix in their clash error.
- Added 4 tests for skills moving between groups and accepted removals.
- Added the local `research` group with `deep-research`, adapted from
  google-gemini/demolab (Apache-2.0): parallel research subagents mapped to each
  harness (Claude Code `general-purpose`, OMP `task`, sequential tracks on Codex).
- Added the `omp-plugin` external method: installs a marketplace plugin with OMP's own
  `omp plugin` CLI (OMP reads Claude's marketplace format), with idempotent install,
  update (marketplace refresh + forced upgrade), uninstall and status checks.
- agent-skills, aae and dspy now install for OMP as plugins instead of skill links, so
  OMP gets agent-skills' slash commands and reviewer personas and AAE's main `AAE.md`.
  Existing machines migrate with `python3 manage.py update`.
- Added 6 offline tests for `omp-plugin`, including the skills-to-plugin migration.
- `spartan-gpu-jobs`: batch-capable GPU inference must now sweep batch size from a
  baseline toward the safe-memory boundary in an isolated pilot, keep about 20% headroom,
  pick the fastest validated batch, and report the sweep (largest safe batch, untested range).
- Docs: moved the external group reference to `docs/external-groups.md` (with steps for
  adding one); the README keeps a short summary, and per-group caveats are now group notes.
- README: added a copy-paste prompt for installing chosen groups for chosen harnesses
  by asking an agent in Claude Code or OMP.
- Added the `dspy` group (OmidZamani/dspy-skills, 22 skills including the MIPROv2, GEPA,
  SIMBA and BootstrapFewShot optimizers): plugin for Claude Code, skills for Codex and OMP.
- README: the group table now says what each group does and when to use it; install
  methods per harness moved to a second table.
- Added the `aae` group (CHSZLab/AgenticAlgorithmEngineering): the `aae@aae` plugin for
  Claude Code and the `claude-plugin/skills/aae` skill for Codex and OMP.
- Added `bootstrap.sh`, a fresh-machine entry point: prerequisite checks (including the
  macOS Python stub), clone, dry-run plan, confirmation via the terminal or `--yes`,
  install and `doctor`. It is safe to pipe from `gh api` and has 5 offline tests.
- Added external groups: a group can point at another Git repository and install it
  per harness with `skills` (managed copies), `claude-plugin` or `script` methods,
  with origin-checked checkouts, deliberate fast-forward updates, a CLI preflight,
  `uninstall --skip-native`, and status checks for checkouts and Claude plugins.
- Added the `agent-skills` group (DavidSamuell/agent-skills fork: skills for Codex/OMP,
  plugin for Claude Code) and the `llm-wiki` group (`~/wiki` via its `setup.sh`,
  Claude Code and OMP).
- `install --all` now skips harnesses a group does not support.
- Added 10 offline tests for external groups.
- Introduced the `spartan-hpc` group with CPU and GPU submission skills, including
  mandatory duplicate-work preflight and separate submission/resource quota checks.
- Added the `general` group with the portable `using-git-worktrees` isolation skill.
- Added explicit group/harness installation for Codex, OMP and Claude Code using
  shared managed copies and per-skill compatibility links.
- Added deliberate updates, dry-runs, drift diagnostics and ownership-aware uninstall.
- Added strict manifests, exact-match adoption, path/conflict checks, serialized
  mutations, staged hash validation and rollback on caught write failures.
- Added 18 isolated behavioral regression tests and documented the installation
  lifecycle, safety boundaries and future native command/hook adapter requirements.
