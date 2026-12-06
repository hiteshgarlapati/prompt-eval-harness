"""Step 4: how often does the AI judge agree with your hand marks?

Two numbers:
- Agreement: % of the 25 where judge and human gave the same verdict.
- Cohen's kappa: agreement after removing what you'd get by luck.
  (If 90% of replies pass, a judge that always says PASS gets 90% agreement
  but kappa 0.) Rough guide: >0.8 excellent, 0.6-0.8 good, 0.4-0.6 moderate, <0.4 poor.
Writes judge_validation/agreement.md.
"""
import csv
import json
import os
from collections import Counter

from config import JUDGE, PASS_MARK
from harness import read_jsonl, results_dir, utf8_console, validation_dir



def main():
    utf8_console()
    VAL_DIR = validation_dir()
    labels_file = os.path.join(VAL_DIR, "human_labels.csv")
    if not os.path.exists(labels_file):
        print("No hand marks yet. Run: python mark_by_hand.py")
        return
    human = {r["item"]: r for r in csv.DictReader(open(labels_file, encoding="utf-8-sig"))}
    graded = {f"{r['model']}|{r['ticket_id']}|{r['run']}": r
              for r in read_jsonl(os.path.join(results_dir(), "graded.jsonl"))}

    pairs = [(item, h["human_verdict"], graded[item]["judge"]["verdict"], h["note"], graded[item]["judge"].get("reason", ""))
             for item, h in human.items() if item in graded]
    n = len(pairs)
    if n == 0:
        print("No overlap between hand marks and graded results.")
        return

    agree = sum(1 for _, h, j, _, _ in pairs if h == j)
    po = agree / n
    h_pass = sum(1 for _, h, _, _, _ in pairs if h == "PASS") / n
    j_pass = sum(1 for _, _, j, _, _ in pairs if j == "PASS") / n
    pe = h_pass * j_pass + (1 - h_pass) * (1 - j_pass)
    kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0

    cm = {(h, j): 0 for h in ("PASS", "FAIL") for j in ("PASS", "FAIL")}
    for _, h, j, _, _ in pairs:
        cm[(h, j)] += 1

    ok = po >= PASS_MARK["judge_agreement"]
    lines = [
        "# AI judge vs hand marking",
        "",
        f"Judge: **{JUDGE['label']}** · items marked: **{n}**",
        "",
        "Who marked them: " + ", ".join(f"{who}: {c}" for who, c in
                                         Counter(h.get("marked_by") or "student" for h in human.values()).items()),
        "",
        f"- Agreement: **{agree}/{n} = {po:.0%}** (pass mark {PASS_MARK['judge_agreement']:.0%}: "
        f"**{'MET' if ok else 'NOT MET'}**)",
        f"- Cohen's kappa: **{kappa:.2f}**",
        "",
        "| | Judge PASS | Judge FAIL |",
        "|---|---|---|",
        f"| **Human PASS** | {cm[('PASS', 'PASS')]} | {cm[('PASS', 'FAIL')]} (judge too strict) |",
        f"| **Human FAIL** | {cm[('FAIL', 'PASS')]} (judge too lenient) | {cm[('FAIL', 'FAIL')]} |",
        "",
        "## Disagreements",
        "",
    ]
    dis = [p for p in pairs if p[1] != p[2]]
    if not dis:
        lines.append("None.")
    for item, h, j, note, reason in dis:
        lines += [f"- **{item}**: human {h}, judge {j}.",
                  f"  - Marker's note: {note or '(none)'}",
                  f"  - Judge's reason: {reason}"]
    md = "\n".join(lines) + "\n"
    open(os.path.join(VAL_DIR, "agreement.md"), "w", encoding="utf-8").write(md)
    json.dump({"n": n, "agreement": po, "kappa": kappa, "met": ok},
              open(os.path.join(VAL_DIR, "agreement.json"), "w"), indent=1)
    print(md)


if __name__ == "__main__":
    main()
