"""Create a runnable demo: python3 setup_demo.py NEW_FOLDER"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

source, target = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
target.mkdir(parents=True)
shutil.copytree(str(source / "project"), str(target / "project"))
(target / "project" / "README.md").write_text("Demo project\n")
for name in ("evaluate.py", "fake_agent.py"):
    shutil.copyfile(str(source / name), str(target / name))

WORDS = {"billing": "invoice", "shipping": "package", "technical": "error", "general": "opening hours"}
for split, folder, count in (("train", "data", 6), ("dev", "data", 3), ("test", "held_out", 5)):
    (target / folder).mkdir(exist_ok=True)
    (target / folder / (split + ".jsonl")).write_text("".join(
        json.dumps({"id": "%s-%s-%d" % (split, label, i), "text": "Question %d about my %s" % (i, word), "label": label}) + "\n"
        for label, word in WORDS.items() for i in range(count)))

git = ["git", "-C", str(target / "project"), "-c", "user.name=demo", "-c", "user.email=demo@localhost", "-c", "commit.gpgsign=false"]
subprocess.run(git + ["init", "-q"], check=True)
subprocess.run(git + ["add", "-A"], check=True)
subprocess.run(git + ["commit", "-q", "-m", "Starting harness"], check=True)

command = [sys.executable, str(target / "fake_agent.py"), "{prompt}"]
(target / "mh.json").write_text(json.dumps({
    "repo": "project", "editable": ["harness/"], "protected": ["evaluate.py", "data"],
    "evaluate": [sys.executable, "evaluate.py", "--candidate", "{candidate}", "--split", "{split}", "--out", "{out}", "--traces", "{traces}"],
    "test": {"paths": ["held_out"], "env": {"DEMO_TEST_DATA": str(target / "held_out")}},
    "agent": {"read": command, "write": command}, "proposals": 5, "dispatch": 4,
    "budget": {"run_cost_usd": 5, "agent_call_usd": 0.01},
}, indent=2) + "\n")
print("Demo ready in %s" % target)
