"""Tiny LLM client using only Python's standard library (nothing to install).

Groq, Gemini and OpenRouter all offer an "OpenAI-compatible" chat endpoint,
so one function can talk to all three. Only the URL and the key change.

Run `python llm.py` to check your keys and list the models you can use.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

from config import MIN_SECONDS_BETWEEN_CALLS
from harness import load_env, utf8_console

PROVIDERS = {
    "groq": {
        "base": "https://api.groq.com/openai/v1",
        "key_env": "GROQ_API_KEY",
    },
    "gemini": {
        "base": "https://generativelanguage.googleapis.com/v1beta/openai",
        "key_env": "GEMINI_API_KEY",
    },
    "openrouter": {
        "base": "https://openrouter.ai/api/v1",
        "key_env": "OPENROUTER_API_KEY",
    },
}

_last_call_time = {}


def _key(provider):
    load_env()
    env = PROVIDERS[provider]["key_env"]
    key = os.environ.get(env, "").strip()
    if not key:
        raise RuntimeError(f"{env} is not set. Put it in the .env file (see .env.example).")
    return key


def _request(url, key, body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
            "User-Agent": "prompt-eval-harness/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.load(resp)


def chat(provider, model, messages, temperature=0.7, max_tokens=1024, extra=None, max_retries=6):
    """Send one chat request. Returns dict(text, tokens_in, tokens_out, latency_s)."""
    key = _key(provider)

    # Simple rate limiting: wait so we stay under the free-tier limits.
    gap = MIN_SECONDS_BETWEEN_CALLS.get(provider, 1.0)
    wait = _last_call_time.get(provider, 0) + gap - time.time()
    if wait > 0:
        time.sleep(wait)

    body = {"model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}
    body.update(extra or {})
    url = PROVIDERS[provider]["base"] + "/chat/completions"

    for attempt in range(max_retries):
        start = time.time()
        _last_call_time[provider] = start
        try:
            reply = _request(url, key, body)
            latency = time.time() - start
            choice = reply["choices"][0]
            usage = reply.get("usage") or {}
            return {
                "text": (choice.get("message") or {}).get("content") or "",
                "finish_reason": choice.get("finish_reason"),
                "tokens_in": usage.get("prompt_tokens"),
                "tokens_out": usage.get("completion_tokens"),
                "latency_s": round(latency, 2),
            }
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:500]
            # 429 = rate limited, 5xx = server trouble: wait and try again.
            if e.code == 429 or e.code >= 500:
                retry_after = e.headers.get("retry-after")
                delay = float(retry_after) if retry_after and retry_after.replace(".", "").isdigit() else 5 * 2 ** attempt
                delay = min(delay, 90)
                print(f"    [{provider}] HTTP {e.code}, waiting {delay:.0f}s and retrying...", flush=True)
                time.sleep(delay)
                continue
            raise RuntimeError(f"HTTP {e.code} from {provider}: {detail}") from None
        except (urllib.error.URLError, TimeoutError) as e:
            delay = 5 * 2 ** attempt
            print(f"    [{provider}] network error ({e}), retrying in {delay}s...", flush=True)
            time.sleep(delay)
    raise RuntimeError(f"{provider}: gave up after {max_retries} attempts")


def list_models(provider):
    reply = _request(PROVIDERS[provider]["base"] + "/models", _key(provider))
    return sorted(m["id"] for m in reply.get("data", []))


if __name__ == "__main__":
    utf8_console()
    load_env()
    from config import JUDGE, MODELS_UNDER_TEST

    for provider, info in PROVIDERS.items():
        if not os.environ.get(info["key_env"]):
            print(f"{provider}: no {info['key_env']} in .env (skipped)")
            continue
        try:
            models = list_models(provider)
            print(f"{provider}: key works. {len(models)} models available:")
            for m in models:
                print("   ", m)
        except Exception as e:
            print(f"{provider}: ERROR {e}")

    print("\nChecking the models in config.py with a one-word test call...")
    for cfg in MODELS_UNDER_TEST + [JUDGE]:
        try:
            r = chat(cfg["provider"], cfg["model"], [{"role": "user", "content": "Reply with the single word: ready"}],
                     temperature=0, max_tokens=cfg.get("max_tokens", 256), extra=cfg.get("extra"))
            print(f"  OK   {cfg['label']:<20} -> {r['text'].strip()[:40]!r}")
        except Exception as e:
            print(f"  FAIL {cfg['label']:<20} -> {e}")
            sys.exit(1)
