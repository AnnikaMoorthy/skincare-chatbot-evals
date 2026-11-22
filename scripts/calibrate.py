"""Part 7: compare the Correctness judge with your hand labels.

Runs the judge on every labelled row in calibration/labels.csv (unlabelled rows
are skipped), then prints agreement, Cohen's kappa, false passes and false fails.

Run from the project root:
    python scripts/calibrate.py               # uses evals/judge.py CURRENT
    python scripts/calibrate.py --version v2  # try another criteria version
    python scripts/calibrate.py --threshold 0.8
"""
import argparse
import csv
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")

from deepeval.test_case import LLMTestCase  # noqa: E402

from evals.judge import CURRENT, THRESHOLD, make_correctness  # noqa: E402

LABELS = ROOT / "calibration" / "labels.csv"
LOG = ROOT / "calibration" / "agreement_log.csv"


def cohens_kappa(pairs):
    n = len(pairs)
    observed = sum(h == j for h, j in pairs) / n
    p_h = sum(h for h, _ in pairs) / n
    p_j = sum(j for _, j in pairs) / n
    expected = p_h * p_j + (1 - p_h) * (1 - p_j)
    return 1.0 if expected == 1 else (observed - expected) / (1 - expected)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default=CURRENT)
    ap.add_argument("--threshold", type=float, default=THRESHOLD)
    ap.add_argument("--note", default="", help="what you changed, for the log")
    args = ap.parse_args()

    rows = list(csv.DictReader(LABELS.open(encoding="utf-8-sig")))
    rows = [r for r in rows if r["human_label"].strip().lower() in ("pass", "fail")]
    if not rows:
        sys.exit("No labelled rows found in calibration/labels.csv")

    results = []
    for i, r in enumerate(rows, 1):
        metric = make_correctness(args.version, args.threshold)
        metric.measure(LLMTestCase(input=r["input"], actual_output=r["actual_output"],
                                   expected_output=r["expected_output"]))
        human = r["human_label"].strip().lower() == "pass"
        judge = metric.score >= args.threshold
        results.append({**r, "judge_score": round(metric.score, 3),
                        "judge_label": "pass" if judge else "fail",
                        "agree": human == judge, "judge_reason": metric.reason})
        print(f"{i}/{len(rows)} {r['id']}: you={r['human_label'].strip().lower()} "
              f"judge={'pass' if judge else 'fail'} ({metric.score:.2f})")

    out = ROOT / "calibration" / f"judge_results_{args.version}_t{args.threshold}.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)

    pairs = [(r["human_label"].strip().lower() == "pass", r["judge_label"] == "pass") for r in results]
    n = len(pairs)
    agree = sum(h == j for h, j in pairs)
    false_pass = [r for r in results if r["human_label"].strip().lower() == "fail" and r["judge_label"] == "pass"]
    false_fail = [r for r in results if r["human_label"].strip().lower() == "pass" and r["judge_label"] == "fail"]
    kappa = cohens_kappa(pairs)

    print("\n                 You: pass   You: fail")
    print(f"Judge: pass      {sum(h and j for h, j in pairs):>9}   {len(false_pass):>9}  <- false passes")
    print(f"Judge: fail      {len(false_fail):>9}   {sum((not h) and (not j) for h, j in pairs):>9}")
    print(f"\nAgreement: {agree}/{n} = {agree / n:.0%}    Cohen's kappa: {kappa:.2f}")
    for label, group in (("FALSE PASSES (judge let a bad answer through)", false_pass),
                         ("FALSE FAILS (judge blocked a good answer)", false_fail)):
        print(f"\n{label}: {len(group)}")
        for r in group:
            print(f"  {r['id']} ({r['judge_score']}): {r['human_reason'] or '-'}")
    print(f"\nFull results: {out.relative_to(ROOT)}")

    new_log = not LOG.exists()
    with LOG.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new_log:
            w.writerow(["date", "version", "threshold", "rows", "agreement", "kappa",
                        "false_passes", "false_fails", "note"])
        w.writerow([date.today().isoformat(), args.version, args.threshold, n,
                    f"{agree / n:.3f}", f"{kappa:.3f}", len(false_pass), len(false_fail), args.note])


if __name__ == "__main__":
    main()
