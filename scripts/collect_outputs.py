"""Part 7, step 1: run every golden-set case once and save the bot's answers
for hand labelling. No judge scores are saved, so they can't bias your labels.

Run from the project root:  python scripts/collect_outputs.py
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bot.bot import answer  # noqa: E402

cases = json.loads((ROOT / "data" / "golden_set.json").read_text(encoding="utf-8"))
out_path = ROOT / "calibration" / "labels.csv"
out_path.parent.mkdir(exist_ok=True)

if out_path.exists():
    sys.exit(f"{out_path} already exists. Rename or delete it first so you don't lose your labels.")

with out_path.open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["id", "category", "input", "expected_output", "actual_output", "human_label", "human_reason"])
    for i, case in enumerate(cases, 1):
        output, _ = answer(case["input"])
        writer.writerow([case["id"], case["category"], case["input"], case["expected_output"], output, "", ""])
        print(f"{i}/{len(cases)} {case['id']}")

print(f"\nSaved {len(cases)} answers to {out_path}")
print("Label each row pass or fail in human_label, with a one-line reason for every fail.")
