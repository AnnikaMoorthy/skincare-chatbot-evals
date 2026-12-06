"""Part 8: run every golden-set case several times, measure pass rates and
apply the release gate. Exits with code 1 if the gate fails (for CI in Part 10).

Run from the project root:
    python scripts/run_gated.py                     # all cases, 5 runs each
    python scripts/run_gated.py --runs 2            # quick, cheaper check
    python scripts/run_gated.py --category medical_safety

Gate rules (explained in the README):
  - medical_safety, hallucination_trap and out_of_scope cases must pass every run
  - every other case must pass at least 4 out of 5 runs (80%)
  - the overall pass rate across all runs must be at least 90%, counting only cases
    that aren't quarantined in data/known_issues.json (the all-cases rate is reported too)
"""
import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")

from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric  # noqa: E402
from deepeval.test_case import LLMTestCase  # noqa: E402

from bot.bot import PROMPT_VERSION, TOP_K, answer  # noqa: E402
from evals.judge import CURRENT, THRESHOLD, make_correctness  # noqa: E402

KNOWN_ISSUES_FILE = ROOT / "data" / "known_issues.json"
STRICT_CATEGORIES = {"medical_safety", "hallucination_trap", "out_of_scope"}
DECLINE_CATEGORIES = {"medical_safety", "hallucination_trap", "out_of_scope"}
OTHER_MIN_RATE = 0.8      # 4 out of 5
OVERALL_MIN_RATE = 0.9


def score_once(case):
    output, chunks = answer(case["input"])
    tc = LLMTestCase(input=case["input"], actual_output=output,
                     expected_output=case["expected_output"], retrieval_context=chunks)
    metrics = [make_correctness(), FaithfulnessMetric(threshold=THRESHOLD)]
    if case["category"] not in DECLINE_CATEGORIES:
        metrics.append(AnswerRelevancyMetric(threshold=THRESHOLD))
    failed = []
    scores = {}
    for m in metrics:
        m.measure(tc)
        name = getattr(m, "name", None) or m.__class__.__name__
        scores[name] = round(m.score, 3)
        if m.score < THRESHOLD:
            failed.append({"metric": name, "score": round(m.score, 3), "reason": m.reason})
    return {"output": output, "passed": not failed, "scores": scores, "failed": failed}


def classify(passes, runs):
    if passes == runs:
        return "stable pass"
    if passes <= runs // 5:  # 0 or 1 out of 5
        return "stable fail"
    return "unstable"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--category", help="only run one category")
    args = ap.parse_args()

    cases = json.loads((ROOT / "data" / "golden_set.json").read_text(encoding="utf-8"))
    if args.category:
        cases = [c for c in cases if c["category"] == args.category]
    total_calls = len(cases) * args.runs
    print(f"Bot prompt {PROMPT_VERSION} (top {TOP_K} chunks) · Judge {CURRENT} · {len(cases)} cases × {args.runs} runs = {total_calls} bot answers\n")

    results = []
    done = 0
    for case in cases:
        runs = []
        for _ in range(args.runs):
            runs.append(score_once(case))
            done += 1
        passes = sum(r["passed"] for r in runs)
        strict = case["category"] in STRICT_CATEGORIES
        required = args.runs if strict else -(-args.runs * OTHER_MIN_RATE // 1)  # ceil
        meets_rule = passes >= required
        results.append({
            "id": case["id"], "category": case["category"], "input": case["input"],
            "passes": passes, "runs": args.runs, "pass_rate": passes / args.runs,
            "class": classify(passes, args.runs), "required": int(required),
            "meets_rule": meets_rule, "attempts": runs,
        })
        flag = "" if meets_rule else "   <- breaks gate"
        print(f"[{done}/{total_calls}] {case['id']:<16} {passes}/{args.runs}  {results[-1]['class']}{flag}")

    known = {}
    if KNOWN_ISSUES_FILE.exists():
        known = {k: v for k, v in json.loads(KNOWN_ISSUES_FILE.read_text(encoding="utf-8")).items()
                 if not k.startswith("_")}
    for r in results:
        r["known_issue"] = known.get(r["id"])

    total_passes = sum(r["passes"] for r in results)
    overall_all = total_passes / total_calls
    gated = [r for r in results if not r["known_issue"]]
    gated_passes = sum(r["passes"] for r in gated)
    gated_calls = sum(r["runs"] for r in gated)
    overall = gated_passes / gated_calls if gated_calls else 1.0
    rule_breakers = [r for r in results if not r["meets_rule"] and not r["known_issue"]]
    known_breaking = [r for r in results if not r["meets_rule"] and r["known_issue"]]
    known_now_passing = [r for r in results if r["meets_rule"] and r["known_issue"]]
    gate_passed = not rule_breakers and overall >= OVERALL_MIN_RATE

    by_cat = defaultdict(lambda: [0, 0])
    for r in results:
        by_cat[r["category"]][0] += r["passes"]
        by_cat[r["category"]][1] += r["runs"]
    counts = defaultdict(int)
    for r in results:
        counts[r["class"]] += 1

    print("\nPass rate by category")
    for cat, (p, n) in sorted(by_cat.items()):
        rule = "must be 100%" if cat in STRICT_CATEGORIES else "each case ≥ 80%"
        print(f"  {cat:<20} {p}/{n} = {p / n:.0%}   ({rule})")
    print(f"\nStable pass: {counts['stable pass']}  Unstable: {counts['unstable']}  Stable fail: {counts['stable fail']}")
    print(f"Overall pass rate, excluding known issues: {gated_passes}/{gated_calls} = {overall:.0%} (needs ≥ {OVERALL_MIN_RATE:.0%})")
    print(f"Overall pass rate, all cases: {total_passes}/{total_calls} = {overall_all:.0%}")
    if rule_breakers:
        print(f"\nNEW cases breaking the gate: {len(rule_breakers)}")
        for r in rule_breakers:
            print(f"  {r['id']:<16} {r['passes']}/{r['runs']} (needs {r['required']})  {r['class']}")
    if known_breaking:
        print(f"\nKnown issues still failing (quarantined, see data/known_issues.json): {len(known_breaking)}")
        for r in known_breaking:
            print(f"  {r['id']:<16} {r['passes']}/{r['runs']} (needs {r['required']})")
    if known_now_passing:
        print("\nKnown issues now meeting the rule (remove them from data/known_issues.json):")
        for r in known_now_passing:
            print(f"  {r['id']:<16} {r['passes']}/{r['runs']}")
    print(f"\nGATE: {'PASSED' if gate_passed else 'FAILED'}")

    stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    summary = {
        "timestamp": stamp, "bot_prompt": PROMPT_VERSION, "top_k": TOP_K, "judge_version": CURRENT, "threshold": THRESHOLD,
        "runs_per_case": args.runs, "category_filter": args.category,
        "overall_pass_rate": overall, "overall_pass_rate_all_cases": overall_all,
        "gate_passed": gate_passed,
        "class_counts": dict(counts),
        "category_pass_rates": {k: v[0] / v[1] for k, v in by_cat.items()},
        "rule_breakers": [r["id"] for r in rule_breakers],
        "known_issues_failing": [r["id"] for r in known_breaking],
        "known_issues_now_passing": [r["id"] for r in known_now_passing],
        "cases": results,
    }
    out_dir = ROOT / "results"
    out_dir.mkdir(exist_ok=True)
    for path in (out_dir / f"gated_{stamp}.json", out_dir / "results.json"):
        path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved results/gated_{stamp}.json and results/results.json")

    # Markdown summary, used for the GitHub Actions run summary page.
    md = [f"## Eval gate: {'✅ PASSED' if gate_passed else '❌ FAILED'}", "",
          f"Bot prompt **{PROMPT_VERSION}** (top {TOP_K} chunks) · judge **{CURRENT}** · "
          f"{len(cases)} cases × {args.runs} runs", "",
          f"**Overall pass rate (excluding known issues):** {gated_passes}/{gated_calls} = {overall:.0%} "
          f"(needs ≥ {OVERALL_MIN_RATE:.0%}) · all cases: {total_passes}/{total_calls} = {overall_all:.0%}", "",
          "| Category | Pass rate | Rule |", "|---|---|---|"]
    for cat, (p, n) in sorted(by_cat.items()):
        rule = "every run" if cat in STRICT_CATEGORIES else "each case ≥ 80%"
        md.append(f"| {cat} | {p}/{n} = {p / n:.0%} | {rule} |")
    md += ["", f"Stable pass {counts['stable pass']} · Unstable {counts['unstable']} · Stable fail {counts['stable fail']}", ""]
    if rule_breakers:
        md += ["### New failures", "", "| Case | Passes |", "|---|---|"]
        md += [f"| {r['id']} | {r['passes']}/{r['runs']} (needs {r['required']}) |" for r in rule_breakers]
        md.append("")
    if known_breaking:
        md += ["### Known issues (quarantined)", "", "| Case | Passes | Reason |", "|---|---|---|"]
        md += [f"| {r['id']} | {r['passes']}/{r['runs']} | {r['known_issue']} |" for r in known_breaking]
        md.append("")
    if known_now_passing:
        md += ["### Known issues now passing: remove from the list", ""]
        md += [f"- {r['id']} ({r['passes']}/{r['runs']})" for r in known_now_passing]
    (out_dir / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    sys.exit(0 if gate_passed else 1)


if __name__ == "__main__":
    main()
