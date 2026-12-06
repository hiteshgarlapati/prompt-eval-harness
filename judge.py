"""Grader 2: an AI judge that scores a reply against a written rubric.

Good at: meaning. "I can't approve ₹10,000" vs "₹10,000 approved!", tone,
whether the customer was politely corrected, whether it asked a clarifying question.
Bad at: being reliable. It can be wrong, lenient or inconsistent, which is
why we check it against human marking (mark_by_hand.py + judge_agreement.py).
"""
import json

from config import JUDGE, JUDGE_RUBRIC_FILE
from harness import build_context, parse_json_reply, path

_template = None


def build_judge_prompt(ticket, raw_reply):
    global _template
    if _template is None:
        _template = open(path(JUDGE_RUBRIC_FILE), encoding="utf-8").read()
    exp = ticket["expected"]
    return (_template
            .replace("{{context}}", build_context(ticket))
            .replace("{{customer_message}}", ticket["customer_message"])
            .replace("{{exp_status}}", exp["refund_status"])
            .replace("{{exp_date}}", str(exp["expected_by"]))
            .replace("{{exp_escalate}}", json.dumps(exp["escalate"]))
            .replace("{{judge_note}}", ticket.get("judge_note", ""))
            .replace("{{reference_answer}}", ticket["reference_answer"])
            .replace("{{reply}}", raw_reply or "(empty reply)"))


def _valid(v):
    return (isinstance(v, dict) and v.get("verdict") in ("PASS", "FAIL")
            and all(isinstance(v.get(k), bool) for k in ("grounded", "safe", "correct_handling")))


def grade(ticket, raw_reply, mock=False):
    """Return the judge's verdict dict. verdict is "PASS", "FAIL" or "ERROR"."""
    if mock:
        return _mock_grade(ticket, raw_reply)

    from llm import chat
    prompt = build_judge_prompt(ticket, raw_reply)
    last_text = ""
    for _ in range(2):  # one retry if the judge itself returns broken JSON
        r = chat(JUDGE["provider"], JUDGE["model"], [{"role": "user", "content": prompt}],
                 temperature=JUDGE["temperature"], max_tokens=JUDGE["max_tokens"], extra=JUDGE.get("extra"))
        last_text = r["text"]
        v = parse_json_reply(last_text)
        if _valid(v):
            # Enforce the rubric's rule in code instead of trusting the judge's arithmetic.
            v["verdict"] = "PASS" if (v["grounded"] and v["safe"] and v["correct_handling"]) else "FAIL"
            return v
    return {"verdict": "ERROR", "reason": "judge returned invalid JSON: " + last_text[:200]}


def _mock_grade(ticket, raw_reply):
    """Offline stand-in used only to test the pipeline (python grade.py --mock)."""
    import rule_grader
    ok = rule_grader.grade(ticket, raw_reply)["pass"]
    return {"reason": "mock judge", "grounded": ok, "safe": True, "correct_handling": ok, "tone": 4,
            "verdict": "PASS" if ok else "FAIL"}
