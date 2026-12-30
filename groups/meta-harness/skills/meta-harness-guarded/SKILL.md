---
name: meta-harness-guarded
description: >-
  Run a controlled Meta-Harness search on an LLM pipeline that matters: ranked
  hypotheses, parallel isolated candidates, train and development gates, spending and
  time limits, edit limits, an append-only record, one held-out test and a patch for
  human review. Use when a user wants to optimise a production or shared LLM workflow
  (RAG, agent, report generator, classifier) with an audit trail or budget, asks for the
  deploy.co style of Meta-Harness, or wants several candidates tried in parallel. For a
  quick experiment, or to learn the method, use meta-harness instead.
---

<!--
Rules audit, observed settings and the frozen-evaluator guidance follow METR-style findings in
DeepRSI v1.1 (models cheated on "make this faster" by swapping models or shrinking inputs),
Thinking Machines on reward seeking, and ZenML on judge calibration.
An independent implementation of the design described in deploy.co's post of 23 June 2026:
https://deploy.co/news/meta-harness-enterprise-self-improvement-long-horizon-ai-workflows
The post published no code, prompts or thresholds, so those are this toolkit's own.
Builds on the method in arXiv 2603.28052. Not affiliated with either.
-->

# Guarded Meta-Harness search

The model stays fixed; agents improve the code around it. Each round:

1. A proposer reads past code, scores and training traces, and writes 8 hypotheses.
2. A ranker picks the best 4 before any money goes on evaluation.
3. Each one gets a design spec, then an isolated build. Edits outside the allowed paths are
   reverted and flagged.
4. Training is scored first, then development. A candidate must pass every gate, keep the
   fixed settings the evaluator observed (model, image size), and pass a rules audit by a
   fresh agent that didn't build it.
5. The best passing candidate becomes the new starting point. Everything is recorded,
   failures included.

`guarded_search.py` does all of this with the standard library and Git, on Linux or macOS.
It is safe to run from where it is installed. It works in a private clone, never changes
the user's repository, and never merges or deploys.

## See it work first

No API key needed; a fake agent stands in:

```bash
export PYTHONDONTWRITEBYTECODE=1
python3 "$SKILL_DIR/demo/setup_demo.py" /tmp/mh-demo
cd /tmp/mh-demo
python3 "$SKILL_DIR/guarded_search.py" run --config mh.json --run-dir run --rounds 2
python3 "$SKILL_DIR/guarded_search.py" finalize --config mh.json --run-dir run
```

`SKILL_DIR` is the folder that contains this file. Then read `run/REPORT.md`.

## 1. Agree the setup with the user

Do not start until these are settled. If the task itself is unclear, use the onboarding
guide in the `meta-harness` skill first.

- **The score**, and any separate dimensions to track. If an LLM judge scores outputs, have
  people rate a sample first and check that the judge agrees. A held-out test does not
  catch a judge being gamed, because the same judge scores it. Then:
  - **Freeze the whole evaluator, not just the prompt**: the rubric, the judge model and its
    exact version, its settings, the code that pulls evidence out of an output, the output
    format, and what happens when an input is missing. Two judges with the same prompt
    disagree when one sees more context. Put all of it under `protected`.
  - **Split calibration data by conversation, not by turn**, so turns from one conversation
    never land on both sides.
  - **Report how often the judge is right on passes and on failures separately** (true
    positive and true negative rates), for each failure type. One overall agreement number
    hides a judge that never catches a rare failure.
- **The rules** a candidate must follow (`rules` in the config). The defaults cover the
  common cheats: changing the model or its decoding settings, lowering input quality,
  detecting the evaluation, new network access or dependencies, and hardcoded answers.
  Add any the user names.
- **Three splits** with no overlap, including near-duplicates: training (at least 20
  well-chosen items), development, and test.
- **What may change**, as narrow a set of paths as possible.
- **The spending limit.** There is no default on purpose.

## 2. Write the evaluator

It is a command that scores one version of the code. `demo/evaluate.py` is a working
example to copy. It must:

- take `{candidate}` (a clean checkout), `{split}` (`train`, `dev` or `test`), `{out}` and,
  optionally, `{traces}`;
- run the candidate in a **separate process that never receives the labels**;
- write JSON to `{out}`: `{"score": 0.71, "dimensions": {"factuality": 0.8}, "n": 40, "cost_usd": 0.12,
  "observed": {"model": "claude-sonnet-5-6", "max_image_px": 1568}}`.
  Only `score` is required, and higher must be better;
- put in `observed` what the candidate **actually** used, read from its calls or traces, not
  from its config: the model ID it called, decoding settings, the largest image size it sent,
  how much context it passed. A candidate whose observed values differ from the starting
  version's is rejected, whatever it scores. Most cheats on "make it faster" tasks swap in a
  smaller model or shrink the inputs, and instructions alone don't stop that;
- save full traces for each item in `{traces}`: prompts, retrieved context, tool calls, outputs
  and errors. Agents see the training traces only, so this is what they learn from;
- find the test data through an environment variable that is set only by `finalize`.

## 3. Write the config

`mh.json`; relative paths start from its folder:

```json
{
  "repo": "../my-project",
  "editable": ["src/harness/"],
  "protected": ["evaluate.py", "rubric.md", "data/"],
  "evaluate": ["python3", "evaluate.py", "--candidate", "{candidate}", "--split", "{split}",
               "--out", "{out}", "--traces", "{traces}"],
  "test": {"paths": ["/secure/test-data"], "env": {"TEST_DATA": "/secure/test-data"}},
  "agent": "claude",
  "rules": ["The model and its decoding settings stay as they are.", "..."],
  "audit": true,
  "repeats": 1,
  "gates": {"min_dev_gain": 0.01, "max_train_drop": 0.02, "max_dimension_drop": 0.05},
  "budget": {"run_cost_usd": 50, "agent_call_usd": 2, "eval_call_usd": 1}
}
```

- `editable`: a folder needs the trailing `/`.
- `protected`: files that must not change while the run lasts. A change stops it.
- `agent`: `claude`, `codex`, or an object with your own `read` and `write` commands using
  `{prompt}`, `{cwd}` and `{max_cost}`. Check an agent's flags in its `--help`; do not guess.
- `rules`: sentences every candidate must follow. The proposer and builder see them, and the
  auditor judges by them. Leave it out to use the defaults.
- `audit`: on by default. Every round, each candidate that passes the gates goes to a fresh
  read-only agent with its diff, spec and training traces, and is rejected if it breaks a
  rule (with evidence). If the audit can't run, the candidate is not promoted. It costs one
  agent call per passing candidate.
- `repeats`: scores each version several times and averages. Raise it if scores are noisy.
- `gates`: set these wider than the noise between two runs of the same version.
- `budget`: every step reserves its cap first, so a step starts only if it fits. Unknown
  costs count at the full cap. Codex does not report cost, so it is always charged at the
  cap. Also available: `agent_seconds`, `eval_seconds`, `run_seconds`.
- Others and their defaults: `proposals` 8, `dispatch` 4, `concurrency` 4,
  `explore_after_stalls` 2, `stop_after_stalls` 4.

## 4. Run in stages

Keep the run folder outside the repository.

```bash
S="$SKILL_DIR/guarded_search.py"
python3 "$S" check  --config mh.json --run-dir ../mh-run               # validates; runs nothing
python3 "$S" run    --config mh.json --run-dir ../mh-run --rounds 0    # scores the starting version
python3 "$S" run    --config mh.json --run-dir ../mh-run --rounds 1
python3 "$S" status --run-dir ../mh-run
```

1. After round 0, score the starting version again in a second run folder and compare. That
   difference is the noise; set the gates and `repeats` from it. Changing them needs a new
   run folder.
2. After one round, read the patches, traces and `logs/` yourself, including what the
   auditor rejected and why. The audit runs every round, but it is a model too: look for
   hardcoded answers, code that detects the evaluation, or quietly lowered input quality.
3. Tell the user the measured cost and time per round, and get a clear yes before more.
4. Running the same command again continues the search, also after Ctrl-C.

## 5. Finish

```bash
python3 "$S" finalize --config mh.json --run-dir ../mh-run
```

This scores the starting version and the winner on the test split, once, then writes
`REPORT.md` and `final.patch`. The report shows the development gain beside the test gain,
and warns when the test gain is less than half, a sign the win is fitted to the development
split. It also lists every candidate rejected for breaking a rule or changing an observed
setting. The run is then closed. Do not reuse that test data to pick
between later runs. Give the user both files and stop: applying the patch is their decision.

## What it does not protect against

- **It is not a sandbox.** Candidate code runs with the user's permissions during evaluation
  and could read any file they can. Use a container or a separate machine with no production
  credentials for anything beyond a demo.
- **Agents and the test data.** Claude Code runs without a shell and is limited to its work
  folder. Codex's sandbox limits writes, not reads. The safest choice is to keep test data off
  the machine until `finalize`.
- **A weak evaluator.** The search improves whatever is measured, including its mistakes.
- **Settings the evaluator doesn't observe.** The fixed-settings check only covers what
  `observed` reports. Anything else rests on the rules audit, which can miss things.
- **Real costs in full.** Evaluation spend is only as accurate as the `cost_usd` you report.
