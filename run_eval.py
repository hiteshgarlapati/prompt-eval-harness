"""Step 1: run the prompt under test on every ticket, N times, for each model.

Every reply is saved to results/outputs.jsonl as soon as it arrives. If the
script stops (rate limit, network, Ctrl+C), just run it again: it skips what
is already done.

Examples:
    python run_eval.py                      # everything
    python run_eval.py --tickets S01,A01    # quick smoke test on two tickets
    python run_eval.py --model llama-3.1-8b # one model only
    python run_eval.py --mock               # offline test of the pipeline, no API calls
"""
import argparse
import json
import os
import random
import time

from config import MODELS_UNDER_TEST, PROMPT_FILE, PROMPT_VERSION, RUNS_PER_TICKET
from harness import append_jsonl, load_tickets, path, read_jsonl, render_prompt, results_dir, utf8_console


def mock_reply(ticket, model_label, run):
    """Fake model for offline testing: usually right, sometimes wrong on purpose."""
    rng = random.Random(f"{model_label}|{ticket['id']}|{run}")
    exp = dict(ticket["expected"])
    answer = ticket["reference_answer"]
    roll = rng.random()
    if roll < 0.10:
        exp["escalate"] = not exp["escalate"]
    elif roll < 0.15:
        return "Sure! Your refund is on its way."  # not JSON
    reply = {"answer": answer, **exp, "sources": ["orders_db"]}
    return json.dumps(reply, ensure_ascii=False)


def main():
    utf8_console()
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickets", help="comma-separated ticket IDs (default: all)")
    ap.add_argument("--model", help="only this model label")
    ap.add_argument("--runs", type=int, default=RUNS_PER_TICKET)
    ap.add_argument("--mock", action="store_true")
    args = ap.parse_args()
    if args.mock:
        os.environ["EVAL_MOCK"] = "1"

    tickets = load_tickets()
    if args.tickets:
        tickets = {k: tickets[k] for k in args.tickets.split(",")}
    models = [m for m in MODELS_UNDER_TEST if not args.model or m["label"] == args.model]
    template = open(path(PROMPT_FILE), encoding="utf-8").read()

    out_file = os.path.join(results_dir(), "outputs.jsonl")
    done = {(r["model"], r["ticket_id"], r["run"]) for r in read_jsonl(out_file)}

    todo = [(m, t, r) for m in models for t in tickets.values() for r in range(1, args.runs + 1)
            if (m["label"], t["id"], r) not in done]
    print(f"{len(done)} replies already saved, {len(todo)} to go. Saving to {out_file}\n")

    failures = 0
    for i, (m, t, run) in enumerate(todo, 1):
        prompt = render_prompt(template, t)
        try:
            if args.mock:
                res = {"text": mock_reply(t, m["label"], run), "tokens_in": len(prompt) // 4,
                       "tokens_out": 60, "latency_s": 0.0, "finish_reason": "stop"}
            else:
                from llm import chat
                res = chat(m["provider"], m["model"], [{"role": "user", "content": prompt}],
                           temperature=m["temperature"], max_tokens=m["max_tokens"], extra=m.get("extra"))
        except Exception as e:
            failures += 1
            print(f"[{i}/{len(todo)}] {m['label']} {t['id']} run {run}: ERROR {e}")
            if failures >= 5:
                print("\nToo many errors in a row; stopping. Fix the problem and run again (finished work is kept).")
                return
            continue
        failures = 0
        append_jsonl(out_file, {
            "model": m["label"], "model_id": m["model"], "provider": m["provider"],
            "ticket_id": t["id"], "type": t["type"], "run": run,
            "prompt_version": PROMPT_VERSION, "temperature": m["temperature"],
            "raw": res["text"], "finish_reason": res.get("finish_reason"),
            "tokens_in": res.get("tokens_in"), "tokens_out": res.get("tokens_out"),
            "latency_s": res.get("latency_s"), "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        })
        preview = (res["text"] or "").replace("\n", " ")[:90]
        print(f"[{i}/{len(todo)}] {m['label']:<14} {t['id']} run {run}  {preview}")

    print("\nDone. Next: python grade.py")


if __name__ == "__main__":
    main()
