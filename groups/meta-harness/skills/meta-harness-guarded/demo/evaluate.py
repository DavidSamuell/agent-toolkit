"""Demo evaluator. Copy its shape: the candidate runs in another process and never sees labels."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

RUNNER = ("import json,sys; import harness.classify as h; "
          "print(json.dumps({'predictions': [h.predict(t) for t in json.load(sys.stdin)], 'model': getattr(h, 'MODEL', None)}))")

parser = argparse.ArgumentParser()
for name in ("candidate", "split", "out", "traces"):
    parser.add_argument("--" + name, required=True)
args = parser.parse_args()

folder = Path(__file__).parent / "data"
if args.split == "test":  # Only the finalize step sets this.
    folder = Path(os.environ["DEMO_TEST_DATA"])
items = [json.loads(line) for line in (folder / (args.split + ".jsonl")).read_text().splitlines()]

environment = {key: value for key, value in os.environ.items() if key != "DEMO_TEST_DATA"}
done = subprocess.run([sys.executable, "-c", RUNNER], cwd=args.candidate, env=environment, check=True,
                      input=json.dumps([item["text"] for item in items]), stdout=subprocess.PIPE, universal_newlines=True)
reply = json.loads(done.stdout)
predictions = reply["predictions"]
assert len(predictions) == len(items)

right = {}
with open(Path(args.traces) / "traces.jsonl", "w") as handle:
    for item, prediction in zip(items, predictions):
        right.setdefault(item["label"], []).append(prediction == item["label"])
        handle.write(json.dumps(dict(item, prediction=prediction)) + "\n")
flat = [value for values in right.values() for value in values]
Path(args.out).write_text(json.dumps({
    "score": sum(flat) / len(flat), "n": len(flat), "cost_usd": 0,
    "observed": {"model": reply["model"]},  # What the candidate really used; the loop rejects a change.
    "dimensions": {label: sum(values) / len(values) for label, values in right.items()}}))
