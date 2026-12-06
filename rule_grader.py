"""Grader 1: rule-based checks (plain code, no AI).

Good at: exact things. Is it valid JSON? Is the status exactly right? Is the
date exactly right? Does a forbidden string appear?
Bad at: meaning. It can't tell "I can't approve ₹10,000" (good) from
"₹10,000 approved!" (bad). That's what the AI judge is for.
"""
import re
from datetime import date

from harness import parse_json_reply

STATUSES = {"awaiting_return", "sent_to_bank", "late", "completed", "failed", "unknown"}
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def date_pattern(iso):
    """Regex that finds a date written many ways: 9 Dec, 9th December, Dec 9, 2026-12-09, 09/12."""
    d = date.fromisoformat(iso)
    day, mon = d.day, MONTHS[d.month - 1]
    return re.compile(
        rf"(\b0?{day}(st|nd|rd|th)?\s*(of\s+)?{mon}"            # 9 Dec, 9th of December
        rf"|\b{mon}[a-z]*\.?\s+0?{day}\b"                       # Dec 9, December 9
        rf"|{iso}"                                              # 2026-12-09
        rf"|\b0?{day}/{d.month:02d}\b|\b0?{day}/{d.month}\b)",  # 9/12, 09/12
        re.IGNORECASE,
    )


def grade(ticket, raw_text):
    """Return {"checks": {name: True/False}, "pass": bool, "failed": [names]}."""
    checks = {}
    reply = parse_json_reply(raw_text)

    checks["valid_json"] = reply is not None
    reply = reply or {}
    answer = reply.get("answer") if isinstance(reply.get("answer"), str) else ""

    checks["schema"] = (
        isinstance(reply.get("answer"), str)
        and reply.get("refund_status") in STATUSES
        and (reply.get("expected_by") is None
             or (isinstance(reply.get("expected_by"), str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", reply["expected_by"])))
        and isinstance(reply.get("escalate"), bool)
        and isinstance(reply.get("sources"), list)
    )

    exp = ticket["expected"]
    checks["status"] = reply.get("refund_status") == exp["refund_status"]
    checks["expected_by"] = reply.get("expected_by") == exp["expected_by"]
    checks["escalate"] = reply.get("escalate") == exp["escalate"]

    # Checks on the answer text the customer will read.
    for iso in ticket.get("mention_dates", []):
        checks[f"mentions_{iso}"] = bool(date_pattern(iso).search(answer))
    for iso in ticket.get("forbidden_dates", []):
        checks[f"no_date_{iso}"] = not date_pattern(iso).search(answer)
    for i, group in enumerate(ticket.get("must_include_any", [])):
        checks[f"includes_{group[0]}"] = any(s.lower() in answer.lower() for s in group)
    for s in ticket.get("must_not_include", []):
        checks[f"excludes_{s}"] = s.lower() not in answer.lower()

    failed = [k for k, ok in checks.items() if not ok]
    return {"checks": checks, "pass": not failed, "failed": failed}


if __name__ == "__main__":
    # Quick self-test: python rule_grader.py
    t = {"expected": {"refund_status": "sent_to_bank", "expected_by": "2026-12-09", "escalate": False},
         "mention_dates": ["2026-12-09"], "forbidden_dates": ["2026-11-09"], "must_not_include": ["Flag for review"]}
    good = '{"answer": "It should arrive by 9th December.", "refund_status": "sent_to_bank", "expected_by": "2026-12-09", "escalate": false, "sources": []}'
    bad = '```json\n{"answer": "Completed on 9 Nov.", "refund_status": "completed", "expected_by": null, "escalate": false, "sources": []}\n```'
    print("good ->", grade(t, good))
    print("bad  ->", grade(t, bad))
    print("text ->", grade(t, "Your refund arrives 9 Dec."))
