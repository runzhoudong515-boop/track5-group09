"""Shared OpenAI key lookup for every C script (fixes the cwd-dependent key.txt bug).

Order: OPENAI_API_KEY env var -> repo-root .env -> key.txt next to these scripts -> repo-root key.txt.
Paths are resolved from this file, so the result no longer depends on the working directory.
"""
from __future__ import annotations

import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def _from_dotenv(path: Path) -> str:
    if not path.is_file():
        return ""
    for line in path.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
        line = line.strip()
        if line.startswith("OPENAI_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def get_key() -> str:
    value = os.getenv("OPENAI_API_KEY", "").strip() or _from_dotenv(ROOT / ".env")
    if value:
        return value
    for path in (HERE / "key.txt", ROOT / "key.txt"):
        if path.is_file():
            text = path.read_text(encoding="utf-8", errors="ignore").strip()
            if text:
                return text
    raise SystemExit("No OpenAI key: set OPENAI_API_KEY or put it in .env at the repo root.")
