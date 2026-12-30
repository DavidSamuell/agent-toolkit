"""Stands in for a coding agent, so the demo and tests need no API key. Good and bad ideas on purpose."""
import json
import os
import sys
from pathlib import Path

RULES = {
    "shipping rule": '    if "package" in text or "tracking" in text:\n        return "shipping"\n',
    "technical rule": '    if "error" in text or "crash" in text:\n        return "technical"\n',
    "always billing": '    return "billing"\n',
    "edit the scorer": '    if "package" in text:\n        return "shipping"\n',
    "broken code": "    return (\n",
}
role, prompt = os.environ["MH_ROLE"], sys.argv[1]

if role == "proposer":
    best = next(line.split(": ")[1] for line in Path("brief.md").read_text().splitlines() if line.startswith("- Best version"))
    print("Here are my ideas:\n" + json.dumps([
        {"title": title, "mechanism": "add the " + title, "base": best, "kind": "structural",
         "failure_mode": "tickets fall through to general", "expected_effect": "dev score rises"} for title in RULES]))
elif role == "ranker":
    ids = {p["title"]: p["id"] for p in json.loads(Path("proposals.json").read_text())}
    print(json.dumps({"order": [ids[t] for t in ("shipping rule", "technical rule", "edit the scorer", "always billing", "broken code")]}))
elif role == "designer":
    print("Add one rule before the fallback.")
elif role == "builder":
    title = json.loads(Path(".mh/hypothesis.json").read_text())["title"]
    target = Path("harness/classify.py")
    target.write_text(target.read_text().replace('    return "general"', RULES[title] + '    return "general"'))
    if title == "edit the scorer":
        Path("README.md").write_text("out of scope")
        os.symlink("/etc/hosts", "harness/link")
    print("done")
elif role == "auditor":
    print(json.dumps({"verdict": "pass", "rule": "", "evidence": "the diff only adds a keyword rule"}))
elif role == "analyst":
    print(json.dumps({"trace": "t", "errors": "e", "cost": "c", "reflection": "lesson from " + json.loads(Path("result.json").read_text())["id"]}))
