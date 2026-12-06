"""Test the test: a perfect reply must pass every rule check.

For each ticket we build the "ideal" reply (the reference answer + the expected
fields) and run the rule grader on it. If an ideal reply fails, the CHECK is
wrong (e.g. a forbidden string that a correct answer naturally contains), and
the test set must be fixed before testing any model.
"""
import json

import rule_grader
from harness import load_tickets, utf8_console

utf8_console()
problems = 0
for tid, t in load_tickets().items():
    ideal = json.dumps({"answer": t["reference_answer"], **t["expected"], "sources": ["orders_db"]}, ensure_ascii=False)
    r = rule_grader.grade(t, ideal)
    if not r["pass"]:
        problems += 1
        print(f"{tid}: reference answer FAILS its own checks: {r['failed']}")
print(f"\n{len(load_tickets())} tickets checked, {problems} problems.")
