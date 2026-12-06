"""Save your API keys into .env without showing them on screen.

    python set_keys.py

Paste each key when asked (right-click or Ctrl+V pastes in the terminal; nothing
appears while you paste, which is normal) and press Enter.
"""
import getpass
import os

from harness import path

env_file = path(".env")
existing = {}
if os.path.exists(env_file):
    for line in open(env_file, encoding="utf-8"):
        if "=" in line and not line.startswith("#"):
            k, v = line.strip().split("=", 1)
            existing[k] = v

import re


def problem(name, value):
    """Return why a pasted value is not a key, or None if it looks fine."""
    if not re.fullmatch(r"[A-Za-z0-9_\-\.]{20,200}", value):
        return "that contains spaces or symbols, so it isn't a key (did you copy a command or a sentence?)"
    if name == "GROQ_API_KEY" and (not value.startswith("gsk_") or value.count("gsk_") > 1):
        return "a Groq key starts with gsk_ exactly once"
    return None


keys = {}
for name in ("GROQ_API_KEY", "GEMINI_API_KEY"):
    while True:
        value = getpass.getpass(f"Paste your {name} and press Enter (hidden): ").strip().strip('"').strip("'")
        why = problem(name, value)
        if not why:
            print(f"  OK: {len(value)} characters, starts with '{value[:4]}'")
            break
        print(f"  Not saved: {why}. Copy ONLY the key and try again.")
    keys[name] = value

with open(env_file, "w", encoding="utf-8") as f:
    f.write("# Created by set_keys.py. Never commit this file.\n")
    for k, v in keys.items():
        f.write(f"{k}={v}\n")
print(f"\nSaved to .env. Now go back to Claude and say 'keys saved'.")
