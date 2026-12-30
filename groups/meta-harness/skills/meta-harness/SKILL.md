---
name: meta-harness
description: >-
  Set up and run a Meta-Harness search: a coding agent repeatedly rewrites the code
  around a fixed LLM (prompts, retrieval, memory, tool logic, orchestration), reading
  every past candidate's code, scores and full traces, while a separate evaluator
  scores each one. Use when a user wants to optimise an LLM pipeline, RAG system,
  agent scaffold or LLM classifier automatically against an evaluation set, or mentions
  Meta-Harness or harness optimisation. Not for tuning model weights, for a one-off
  prompt edit, or for tasks with no repeatable evaluation.
license: MIT
---

<!--
SKILL.md is written for agent-toolkit. ONBOARDING.md, LICENSE and template/ are
unmodified copies from https://github.com/stanford-iris-lab/meta-harness (MIT, commit
58628b7, 20 December 2026), the official code for arXiv 2603.28052. To refresh them,
copy the same paths again and update the commit here and in the toolkit README.
-->

# Meta-Harness

The model stays frozen; the code around it is what changes. Each round, a proposer agent
reads the history on disk and writes a new candidate, and the outer loop validates it,
scores it and logs the result. Failed candidates stay on disk because they are evidence.

Bundled next to this file:

- `ONBOARDING.md`: Stanford's interview guide, which produces `domain_spec.md`.
- `template/`: Stanford's dependency-free starter loop. `template/README.md` covers its
  files and flags.

**Never run or edit `template/` where it is installed.** Copy it into the user's project
first. The toolkit installer tracks this folder, and run output or `__pycache__` in it
counts as drift and blocks updates.

## 1. Check the fit

Continue only if all three hold; otherwise say which one fails and stop.

- The task repeats, so candidates can be compared on the same set of examples.
- Success can be scored consistently.
- Better context, retrieval or control flow could plausibly help with the model fixed.

If there is no evaluation set, building one is the first job. If an LLM judge will score
outputs, compare it with human ratings on a sample first: the search optimises whatever
the judge rewards.

If the pipeline is written in DSPy and only its prompts or few-shot examples should
change, a DSPy optimizer is simpler. If the target is ordinary code with a performance
benchmark, this is the wrong tool; profile and optimise it directly. If the pipeline is in production or shared,
or the user needs budgets, an audit trail or parallel candidates, use `meta-harness-guarded`.

## 2. Write the spec

Follow `ONBOARDING.md` to interview the user and produce `domain_spec.md`. Read existing
code and evaluation data before asking questions. Then stop and get the user's agreement
on the split, the metric, the budget and what the proposer may change.

## 3. Copy the template and smoke-test it

From the user's project, with `SKILL_DIR` set to the folder that contains this file:

```bash
cp -r "$SKILL_DIR/template" ./meta_harness_search
cd meta_harness_search
python3 meta_harness.py --work-dir "$PWD/runs/smoke" --iterations 2 --proposer mock
```

The mock proposer needs no API key. Expect scores of 0.4, 0.8 and 1.0. Use an absolute
`--work-dir`, because the proposer runs inside that folder and is told its path.

## 4. Adapt it

Replace `load_tasks()` and `evaluate_candidate()` in `evaluate.py`, and use the user's
current harness as `candidates/baseline.py`. The template is a skeleton, so close these
gaps before spending money:

- **Hide the label.** The stub passes the whole task to `predict()`, including `label`, so
  a candidate can simply return the answer. Pass only the fields available in real use.
- **Keep the test set out.** Store final test data and results outside `--work-dir` and
  outside any folder the proposer can read. The loop has no final test step; add a separate
  script that is run once at the end.
- **Save full traces.** Record prompts, retrieved context, tool calls, model outputs, errors
  and cost per task, not only the prediction. In the paper's ablation, full traces took
  median accuracy from 34.6 (scores only) to 50.0; adding summaries instead gave 34.9.
- **Add limits.** The template has a timeout for the proposer but none for evaluating a
  candidate, and no spending cap.
- **Track cost if it matters.** The template ranks by score alone. Record context tokens or
  spend and compare the trade-off as well.
- **Protect the evaluator.** Before each round, check that `evaluate.py`,
  `meta_harness.py` and the data are unchanged. The prompt only asks the proposer not to
  edit them.

Extend `_build_proposer_prompt()` with the rules from the spec: change a mechanism, not
just a constant; state a falsifiable hypothesis; never hardcode values from the examples.

## 5. Choose the proposer and its permissions

Candidates are code written by an agent and run on this machine. Use a container or
another isolated environment with no production credentials.

- **Claude Code.** `--proposer claude` starts it with `bypassPermissions`, which turns off
  its prompts. Use that only inside an isolated environment. Otherwise allow file edits in
  the work folder only:

  ```bash
  python3 meta_harness.py --work-dir "$PWD/runs/r1" --iterations 1 \
    --proposer command --proposer-cmd "claude -p {prompt} --permission-mode acceptEdits"
  ```

- **Codex.** `--proposer codex` passes no sandbox flag, and `codex exec` is read-only by
  default, so it cannot write a candidate. Set the sandbox explicitly, and keep the work
  folder inside a Git repository:

  ```bash
  python3 meta_harness.py --work-dir "$PWD/runs/r1" --iterations 1 \
    --proposer command \
    --proposer-cmd "codex exec --sandbox workspace-write --cd {cwd} {prompt}"
  ```

- **Another agent, including OMP.** Use `--proposer command` with its non-interactive
  command. Check the flags in its own `--help`; do not guess them.

## 6. Run in stages

1. Score the baseline and any simple alternatives under the same conditions.
2. Run one or two rounds. Read the candidate, its traces and `iterations/iter_NNN/proposer/`
   yourself. Confirm the proposer used past traces and did not exploit the scorer.
3. Report the measured cost and time per round, and get the user's approval for the total
   before starting a longer run. An agreed budget in the spec is not approval to launch.
4. Run the full search. Note that a gain on a small search set may be noise; repeat close
   calls.

## 7. Finish

Choose the final candidate from search results, then score it and the baseline once on the
test set. Report both scores, the number of examples and runs, the cost, and what changed.
If there was no untouched test set, call the result exploratory. Give the user the diff to
review; do not deploy it for them.
