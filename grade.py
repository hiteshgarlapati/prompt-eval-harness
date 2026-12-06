"""Step 2: grade every saved reply with BOTH graders.

A run PASSES only if every rule check passes AND the AI judge says PASS.
Results go to results/graded.jsonl. Safe to re-run: it skips graded replies.

    python grade.py            # rules + AI judge
    python grade.py --no-judge # rules only (free, instant)
    python grade.py --mock     # offline pipeline test
"""
import argparse
import os

import judge
import rule_grader
from config import JUDGE
from harness import append_jsonl, load_tickets, read_jsonl, results_dir, utf8_console


def main():
    utf8_console()
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-judge", action="store_true")
    ap.add_argument("--mock", action="store_true")
    args = ap.parse_args()
    if args.mock:
        os.environ["EVAL_MOCK"] = "1"

    tickets = load_tickets()
    outputs = read_jsonl(os.path.join(results_dir(), "outputs.jsonl"))
    graded_file = os.path.join(results_dir(), "graded.jsonl")
    done = {(r["model"], r["ticket_id"], r["run"]) for r in read_jsonl(graded_file)
            if r.get("judge", {}).get("verdict") in ("PASS", "FAIL") or args.no_judge}

    todo = [o for o in outputs if (o["model"], o["ticket_id"], o["run"]) not in done]
    print(f"{len(outputs)} replies, {len(todo)} to grade. Judge: {'off' if args.no_judge else JUDGE['label']}\n")

    for i, o in enumerate(todo, 1):
        t = tickets[o["ticket_id"]]
        rules = rule_grader.grade(t, o["raw"])
        if args.no_judge:
            verdict = {"verdict": "SKIPPED"}
        else:
            try:
                verdict = judge.grade(t, o["raw"], mock=args.mock)
            except Exception as e:
                print(f"Judge call failed ({e}). Stopping; run grade.py again later to continue.")
                return
        final = rules["pass"] and verdict.get("verdict") == "PASS"
        append_jsonl(graded_file, {
            "model": o["model"], "ticket_id": o["ticket_id"], "type": o["type"], "run": o["run"],
            "rules": rules, "judge": verdict, "pass": final,
        })
        print(f"[{i}/{len(todo)}] {o['model']:<14} {o['ticket_id']} run {o['run']}  "
              f"rules={'PASS' if rules['pass'] else 'FAIL ' + ','.join(rules['failed'])}  "
              f"judge={verdict.get('verdict')}")

    print("\nDone. Next: python mark_by_hand.py  (then judge_agreement.py and report.py)")


if __name__ == "__main__":
    main()
