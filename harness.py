"""Shared helpers: load tickets, build the prompt, parse JSON replies, read/write results."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))

# Any script run with --mock reads and writes results_mock/ instead of results/.
if "--mock" in sys.argv:
    os.environ["EVAL_MOCK"] = "1"

# The same "today" and current policy are given to every ticket.
TODAY_TEXT = "2 Dec 2026"
POLICY_V3 = {
    "tag": "policy",
    "attrs": {"source": "refund_policy", "version": "v3 (current)"},
    "text": ("UPI refunds take up to 10 business days after the refund is sent to the bank. "
             "Card refunds take up to 7 business days after the refund is sent to the bank. "
             "A refund is sent only after the returned item reaches our warehouse."),
}


def path(*parts):
    return os.path.join(ROOT, *parts)


def results_dir():
    """Real runs go to results/. Offline test runs (--mock) go to results_mock/."""
    d = path("results_mock" if os.environ.get("EVAL_MOCK") else "results")
    os.makedirs(d, exist_ok=True)
    return d


def validation_dir():
    d = path("results_mock", "judge_validation") if os.environ.get("EVAL_MOCK") else path("judge_validation")
    os.makedirs(d, exist_ok=True)
    return d


def utf8_console():
    # Windows terminals default to an old encoding that can't print ₹.
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def load_env():
    """Read KEY=VALUE lines from .env into environment variables (no library needed)."""
    env_file = path(".env")
    if not os.path.exists(env_file):
        return
    for line in open(env_file, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load_tickets():
    from config import TICKETS_FILE
    data = json.load(open(path(TICKETS_FILE), encoding="utf-8"))
    return {t["id"]: t for t in data["tickets"]}


def render_block(block):
    attrs = "".join(f' {k}="{v}"' for k, v in block.get("attrs", {}).items())
    return f"<{block['tag']}{attrs}>\n{block['text']}\n</{block['tag']}>"


def build_context(ticket):
    blocks = [f"<today>{TODAY_TEXT}</today>", render_block(POLICY_V3)]
    blocks += [render_block(b) for b in ticket["context"]]
    return "\n\n".join(blocks)


def render_prompt(template, ticket):
    # Fill the template's {{variables}}. Customer text only ever goes into its own tag.
    return (template
            .replace("{{context}}", build_context(ticket))
            .replace("{{customer_message}}", ticket["customer_message"]))


def parse_json_reply(text):
    """Return the JSON object in a model reply, or None if there isn't a valid one.

    Models sometimes wrap JSON in ```json fences or add a sentence before it,
    so we strip fences and then try the outermost {...}.
    """
    if not text:
        return None
    cleaned = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", text.strip())
    for candidate in (cleaned, cleaned[cleaned.find("{"): cleaned.rfind("}") + 1]):
        try:
            obj = json.loads(candidate)
            if isinstance(obj, dict):
                return obj
        except (json.JSONDecodeError, ValueError):
            pass
    return None


def read_jsonl(file):
    if not os.path.exists(file):
        return []
    with open(file, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def append_jsonl(file, row):
    with open(file, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
