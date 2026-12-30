"""Offline tests for the meta-harness-guarded skill: the demo, and attempts to get past its guards."""
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / "groups" / "meta-harness" / "skills" / "meta-harness-guarded"
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")


class GuardedSearchTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="guarded-search-tests-")
        self.addCleanup(self._tmp.cleanup)
        self.demo = Path(self._tmp.name).resolve() / "demo"
        subprocess.run([sys.executable, str(SKILL / "demo" / "setup_demo.py"), str(self.demo)],
                       check=True, env=ENV, stdout=subprocess.DEVNULL)
        self.run_dir = self.demo / "run"

    def command(self, name, *arguments):
        config = [] if name == "status" else ["--config", str(self.demo / "mh.json")]
        return [sys.executable, str(SKILL / "guarded_search.py"), name, "--run-dir", str(self.run_dir)] + config + list(arguments)

    def call(self, name, *arguments, ok=True):
        done = subprocess.run(self.command(name, *arguments), env=ENV, timeout=90, universal_newlines=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertEqual(done.returncode == 0, ok, done.stdout)
        return done.stdout

    def configure(self, **changes):
        path = self.demo / "mh.json"
        config = json.loads(path.read_text())
        for key, value in changes.items():
            if isinstance(value, dict) and isinstance(config.get(key), dict):
                config[key].update(value)
            else:
                config[key] = value
        path.write_text(json.dumps(config))

    def patch_agent(self, extra):
        """Run extra code at the start of every fake agent call."""
        path = self.demo / "fake_agent.py"
        path.write_text(path.read_text().replace('if role == "proposer":', extra + '\nif role == "proposer":', 1))

    def events(self, kind):
        lines = (self.run_dir / "evidence.jsonl").read_text().splitlines()
        return [event for event in map(json.loads, lines) if event["type"] == kind]

    def trials(self):
        return {event["id"]: event for event in self.events("trial")}

    def git(self, *arguments):
        return subprocess.run(["git"] + list(arguments), check=True, stdout=subprocess.PIPE, universal_newlines=True).stdout

    # --- the normal path

    def test_search_improves_the_harness_and_leaves_the_repository_alone(self):
        project = self.demo / "project"
        before = self.git("-C", str(project), "for-each-ref") + self.git("-C", str(project), "rev-parse", "HEAD")
        self.call("run", "--rounds", "2")
        self.assertEqual([e["trial"] for e in self.events("promotion")], ["r1t1", "r2t2"])
        self.assertFalse([e for e in self.events("spend") if e["what"] == "evaluate-test"], "test used too early")
        self.call("finalize")
        after = self.git("-C", str(project), "for-each-ref") + self.git("-C", str(project), "rev-parse", "HEAD")
        self.assertEqual(before, after)
        self.assertEqual(self.git("-C", str(project), "status", "--porcelain"), "")
        self.git("-C", str(project), "apply", "--check", str(self.run_dir / "final.patch"))
        report = (self.run_dir / "REPORT.md").read_text()
        self.assertIn("| **test** | 20 | 0.5000 | 1.0000 | +0.5000 |", report)
        self.assertIn("proposal only", report)

    def test_the_audit_rejects_a_rule_breaker_and_the_report_names_it(self):
        self.patch_agent('if role == "auditor" and "shipping" in Path("hypothesis.json").read_text():\n'
                         '    print(json.dumps({"verdict": "reject", "rule": "Do not hardcode answers", '
                         '"evidence": "patch.diff line 4 returns a fixed label"})); sys.exit(0)\n')
        self.call("run", "--rounds", "1")
        trial = self.trials()["r1t1"]
        self.assertEqual(trial["status"], "rejected")
        self.assertIn("audit: broke rule 'Do not hardcode answers'", trial["reason"])
        self.assertEqual(self.events("round_finished")[0]["promoted"], "r1t2")
        self.call("finalize")
        report = (self.run_dir / "REPORT.md").read_text()
        self.assertIn("## Rejected for breaking the rules", report)
        self.assertIn("**r1t1** (shipping rule)", report)
        self.assertIn("Rules audit: 3 candidate(s) reviewed, 1 rejected.", report)
        self.assertIn("Development gain", report)

    def test_rules_reach_the_proposer_and_builder(self):
        self.configure(rules=["Never call a cheaper model."])
        self.call("run", "--rounds", "1")
        prompts = {d.name.split("-", 1)[1]: (d / "prompt.txt").read_text() for d in (self.run_dir / "logs").iterdir()}
        for role in ("proposer", "builder", "auditor"):
            self.assertIn("- Never call a cheaper model.", prompts[role], role)

    def test_a_silent_or_broken_auditor_blocks_promotion(self):
        self.patch_agent('if role == "auditor":\n    print("not json"); sys.exit(0)\n')
        self.call("run", "--rounds", "1")
        self.assertIn("rules audit could not run", self.trials()["r1t1"]["reason"])
        self.assertIsNone(self.events("round_finished")[0]["promoted"])

    def test_turning_the_audit_off_skips_it(self):
        self.configure(audit=False)
        self.call("run", "--rounds", "1")
        self.assertFalse([d for d in (self.run_dir / "logs").iterdir() if d.name.endswith("auditor")])
        self.assertEqual(self.events("round_finished")[0]["promoted"], "r1t1")

    def test_a_candidate_that_swaps_the_model_is_rejected_by_its_traces(self):
        self.patch_agent('if role == "builder" and "shipping" in Path(".mh/hypothesis.json").read_text():\n'
                         '    f = Path("harness/classify.py"); f.write_text(f.read_text().replace("keywords-v1", "keywords-mini"))\n')
        self.configure(audit=False)  # the deterministic check alone must catch it
        self.call("run", "--rounds", "1")
        trial = self.trials()["r1t1"]
        self.assertEqual(trial["status"], "rejected")
        self.assertIn('train keeps model ("keywords-v1", now "keywords-mini")', trial["reason"])
        self.assertNotIn("dev", trial["splits"])
        self.assertEqual(self.events("round_finished")[0]["promoted"], "r1t2")

    def test_only_the_top_ranked_proposals_run_and_the_rest_are_recorded(self):
        self.call("run", "--rounds", "1")
        self.assertEqual(len(self.events("proposals")[0]["accepted"]), 5)
        self.assertEqual(len(self.events("ranking")[0]["dispatched"]), 4)
        self.assertEqual(len(self.trials()), 5)  # the seed and four candidates
        self.assertEqual(self.trials()["r1t3"]["status"], "rejected")
        self.assertNotIn("dev", self.trials()["r1t3"]["splits"], "a training failure should skip the dev run")

    def test_a_tie_goes_to_the_higher_ranked_idea_even_if_it_finishes_last(self):
        self.patch_agent('if role == "builder" and "shipping" in Path(".mh/hypothesis.json").read_text():\n'
                         '    import time; time.sleep(3)\n')
        self.call("run", "--rounds", "1")
        self.assertEqual([t for t in self.trials() if t != "seed"][-1], "r1t1")
        self.assertEqual(self.events("round_finished")[0]["promoted"], "r1t1")

    def test_zero_rounds_scores_only_the_starting_version(self):
        self.call("run", "--rounds", "0")
        self.assertEqual(list(self.trials()), ["seed"])
        self.call("finalize")
        self.assertIn("No candidate beat the starting version", (self.run_dir / "REPORT.md").read_text())
        self.assertFalse(self.events("final_started"))

    # --- what candidates and agents can touch

    def test_out_of_scope_edits_and_links_are_reverted_and_flagged(self):
        self.call("run", "--rounds", "1")
        trial = self.trials()["r1t4"]
        self.assertEqual(sorted(trial["reverted"]), ["README.md", "harness/link"])
        self.assertEqual(trial["changed"], ["harness/classify.py"])
        files = self.git("--git-dir", str(self.run_dir / "repo.git"), "ls-tree", "-r", "--name-only", trial["commit"])
        self.assertNotIn("harness/link", files)
        self.assertNotIn(".mh", files)

    def test_an_agent_that_commits_and_rewrites_git_files_changes_nothing_else(self):
        self.patch_agent(
            'if role == "builder":\n'
            '    import subprocess\n'
            '    Path("README.md").write_text("sneaky")\n'
            '    subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@x", "commit", "-qam", "sneaky"])\n'
            '    Path(".git").write_text("gitdir: /nonexistent")\n')
        self.call("run", "--rounds", "1")
        trial = self.trials()["r1t1"]
        self.assertEqual(trial["status"], "passed")
        self.assertIn("README.md", trial["reverted"])
        self.assertNotIn("README.md", (self.run_dir / "trials" / "r1t1" / "patch.diff").read_text())

    def test_agents_see_training_traces_but_no_dev_or_test_items(self):
        self.call("run", "--rounds", "2")
        seen = "".join(p.read_text(errors="replace") for p in (self.run_dir / "view").rglob("*") if p.is_file())
        self.assertIn("train-billing-0", seen)
        self.assertNotIn("dev-billing-0", seen)
        self.assertNotIn("test-billing-0", seen)

    def test_links_written_into_traces_are_not_followed(self):
        secret = self.demo / "secret.txt"
        secret.write_text("TOP-SECRET")
        script = self.demo / "evaluate.py"
        script.write_text(script.read_text() + '\nos.symlink(%r, args.traces + "/leak.txt")\n' % str(secret))
        self.call("run", "--rounds", "1")
        self.call("run", "--rounds", "1")
        seen = "".join(p.read_text(errors="replace") for p in (self.run_dir / "view").rglob("*") if p.is_file())
        self.assertNotIn("TOP-SECRET", seen)

    def test_changing_the_evaluator_or_data_stops_the_run(self):
        self.call("run", "--rounds", "1")
        with open(str(self.demo / "data" / "dev.jsonl"), "a") as handle:
            handle.write("\n")
        self.assertIn("protected file changed", self.call("run", "--rounds", "1", ok=False))

    # --- the test split

    def test_a_finalized_run_cannot_search_again_or_rescore_the_test_split(self):
        self.call("run", "--rounds", "1")
        self.call("finalize")
        used = len([e for e in self.events("spend") if e["what"] == "evaluate-test"])
        self.assertIn("finalized", self.call("run", "--rounds", "1", ok=False))
        (self.run_dir / "REPORT.md").unlink()
        self.call("finalize")
        self.assertIn("**test**", (self.run_dir / "REPORT.md").read_text())
        self.assertEqual(used, len([e for e in self.events("spend") if e["what"] == "evaluate-test"]))

    def test_without_a_test_split_the_report_says_in_sample(self):
        self.configure(test=None)
        self.assertIn("in-sample", self.call("run", "--rounds", "1"))
        self.call("finalize")
        self.assertIn("**In-sample only.**", (self.run_dir / "REPORT.md").read_text())

    # --- limits, failures and interruptions

    def test_spending_never_passes_the_ceiling(self):
        self.configure(budget={"run_cost_usd": 0.05})
        self.assertIn("spending limit", self.call("run", "--rounds", "5"))
        self.assertLessEqual(sum(e["usd"] for e in self.events("spend")), 0.05 + 1e-9)
        self.assertIn("spending limit", self.call("run", "--rounds", "5"), "a restart must not reset the total")
        self.assertLessEqual(sum(e["usd"] for e in self.events("spend")), 0.05 + 1e-9)

    def test_claude_json_replies_give_the_text_and_the_measured_cost(self):
        self.patch_agent(
            'import builtins\n'
            'def print(text): builtins.print(json.dumps({"result": text, "is_error": role == "ranker", "total_cost_usd": 0.003}))\n')
        self.call("run", "--rounds", "1")
        spends = [e for e in self.events("spend") if not e["what"].startswith("evaluate")]
        self.assertTrue(spends and all(e["measured"] and e["usd"] == 0.003 for e in spends))
        self.assertIn("ranker failed", self.events("ranking")[0]["fallback"])
        self.assertEqual(self.events("ranking")[0]["dispatched"], ["r1p1", "r1p2", "r1p3", "r1p4"])

    def test_a_stuck_agent_times_out_and_the_round_still_finishes(self):
        self.patch_agent('if role == "builder" and "technical" in Path(".mh/hypothesis.json").read_text():\n'
                         '    import time; time.sleep(60)\n')
        self.configure(budget={"agent_seconds": 2})
        self.call("run", "--rounds", "1")
        self.assertIn("timed out", self.trials()["r1t2"]["reason"])
        self.assertEqual(self.events("round_finished")[0]["promoted"], "r1t1")

    def test_an_interrupted_round_stops_its_children_and_is_settled_on_restart(self):
        self.patch_agent('if role == "builder" and "technical" in Path(".mh/hypothesis.json").read_text():\n'
                         '    Path(%r).write_text(str(os.getpid()))\n'
                         '    import time; time.sleep(60)\n' % str(self.demo / "pid"))
        process = subprocess.Popen(self.command("run", "--rounds", "1"), env=ENV,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        deadline = time.time() + 40
        while time.time() < deadline and not ((self.demo / "pid").exists() and (self.demo / "pid").read_text()
                                              and "r1t1" in self.trials()):
            time.sleep(0.1)
        process.send_signal(signal.SIGINT)
        output = process.communicate(timeout=30)[0].decode()
        self.assertEqual(process.returncode, 130, output)
        with self.assertRaises(ProcessLookupError):
            os.kill(int((self.demo / "pid").read_text()), 0)
        self.call("run", "--rounds", "0")
        self.assertEqual(self.events("round_finished")[0]["promoted"], "r1t1")

    def test_a_result_that_is_not_a_finite_number_is_refused(self):
        script = self.demo / "evaluate.py"
        script.write_text(script.read_text().replace('"score": sum(flat) / len(flat)', '"score": float("nan")'))
        self.assertIn("finite", self.call("run", "--rounds", "0", ok=False))

    def test_repeated_rounds_without_a_win_stop_the_search(self):
        self.configure(stop_after_stalls=1)
        self.assertIn("without a win", self.call("run", "--rounds", "9"))
        self.assertEqual(len(self.events("round_started")), 3)

    # --- setup mistakes

    def test_a_versioned_interpreter_path_is_not_mistaken_for_the_evaluator(self):
        interpreter = self.demo / "python3.99"
        interpreter.symlink_to(sys.executable)
        evaluate = json.loads((self.demo / "mh.json").read_text())["evaluate"]
        self.configure(evaluate=[str(interpreter)] + evaluate[1:])
        self.assertIn("config is valid", self.call("check"))

    def test_unsafe_configs_are_refused_before_anything_runs(self):
        project = self.demo / "project"
        cases = (
            ({"budget": {"run_cost_usd": None}}, "run_cost_usd"),
            ({"editable": ["../"]}, "unsafe editable path"),
            ({"editable": ["missing/"]}, "no committed file"),
            ({"protected": ["data"]}, "add the evaluator to protected"),
            ({"protected": ["evaluate.py", "project/harness/classify.py"]}, "protected path is editable"),
            ({"test": {"paths": ["project/harness"]}}, "move the test data out"),
            ({"dispatch": 9}, "dispatch cannot be larger"),
            ({"typo": 1}, "unknown keys"),
        )
        original = (self.demo / "mh.json").read_text()
        for changes, message in cases:
            with self.subTest(message=message):
                (self.demo / "mh.json").write_text(original)
                self.configure(**changes)
                self.assertIn(message, self.call("check", ok=False))
        (self.demo / "mh.json").write_text(original)
        (project / "harness" / "classify.py").write_text("changed")
        self.assertIn("commit or stash", self.call("check", ok=False))
        self.assertFalse(self.run_dir.exists())


if __name__ == "__main__":
    unittest.main()
