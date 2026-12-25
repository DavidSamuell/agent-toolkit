"""Offline checks for the meta-harness skill and its bundled Stanford template."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SKILL = PROJECT_ROOT / "groups" / "meta-harness" / "skills" / "meta-harness"


class MetaHarnessTemplateTests(unittest.TestCase):
    """Run the template from a copy, as the skill tells agents to do."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="meta-harness-tests-")
        self.addCleanup(self._tmp.cleanup)
        self.project = Path(self._tmp.name) / "meta_harness_search"
        shutil.copytree(str(SKILL / "template"), str(self.project))
        self.work = self.project / "runs" / "smoke"

    def run_loop(self, *arguments):
        return subprocess.run(
            [sys.executable, "meta_harness.py", "--work-dir", str(self.work)] + list(arguments),
            cwd=str(self.project), env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=60)

    def scores(self):
        lines = (self.work / "evolution_summary.jsonl").read_text(encoding="utf-8").splitlines()
        return [json.loads(line)["score"] for line in lines]

    def test_mock_smoke_run_matches_the_scores_in_the_skill(self):
        completed = self.run_loop("--iterations", "2", "--proposer", "mock")
        self.assertEqual(completed.returncode, 0, completed.stdout)
        self.assertEqual(self.scores(), [0.4, 0.8, 1.0])
        self.assertTrue((self.work / "iterations" / "iter_002" / "traces.jsonl").is_file())

    def test_command_proposer_passes_the_prompt_as_one_argument(self):
        # The skill's Claude Code and Codex commands rely on {prompt} and {cwd}.
        fake = self.project / "fake_agent.py"
        fake.write_text(
            "import pathlib, sys\n"
            "assert len(sys.argv) == 4, sys.argv\n"
            "assert 'candidate_001.py' in sys.argv[3]\n"
            "target = pathlib.Path(sys.argv[2], 'candidates', 'candidate_001.py')\n"
            "target.write_text('class Harness:\\n    def predict(self, task):\\n        return \"billing\"\\n')\n",
            encoding="utf-8")
        completed = self.run_loop(
            "--iterations", "1", "--proposer", "command",
            "--proposer-cmd", '"%s" "%s" --cd {cwd} {prompt}' % (sys.executable, fake))
        self.assertEqual(completed.returncode, 0, completed.stdout)
        self.assertEqual(self.scores(), [0.4, 0.4])

    def test_upstream_licence_ships_with_the_skill(self):
        self.assertIn("Copyright (c) 2026 Yoonho Lee", (SKILL / "LICENSE").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
