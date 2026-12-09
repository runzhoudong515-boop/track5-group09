# -*- coding: utf-8 -*-
"""Back-translation round trip (EN -> ZH -> EN) as a last automated rewrite attempt.

Rationale: round-tripping through another language changes syntax and word choice far more
than a same-language paraphrase, which is the mechanism DIPPER/TempParaphraser exploit.
Cost: OpenAI tokens only - no GPTZero credits are spent here.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import urllib.request
from pathlib import Path

API = "https://api.openai.com/v1/chat/completions"
CITATION = re.compile(r"\[(P\d+)\]")
SENT = re.compile(r"(?<=[.!?])\s+")


def key() -> str:
    from keys import get_key
    return get_key()


def call(system: str, user: str, model: str, temperature: float = 1.0) -> str:
    payload = {
        "model": model,
        "temperature": temperature,
        "max_tokens": max(800, len(user.split()) * 4),
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    }
    req = urllib.request.Request(
        API, data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"Authorization": f"Bearer {key()}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.load(resp)["choices"][0]["message"]["content"].strip()


TO_ZH = "Translate the academic text into natural Simplified Chinese. Keep [P#] citation tokens unchanged."
TO_EN = ("Translate the Chinese academic text back into English. Keep [P#] citation tokens unchanged. "
         "Write like a human researcher: vary sentence length, avoid formulaic transitions.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", default="outputs/C_para_after.md")
    ap.add_argument("--out", default="outputs/C_backtrans")
    ap.add_argument("--model", default=os.getenv("PARA_MODEL", "gpt-4o-mini"))
    args = ap.parse_args()

    src = Path(args.text).read_text(encoding="utf-8").strip()
    zh = call(TO_ZH, src, args.model, 0.7)
    back = call(TO_EN, zh, args.model, 1.0)

    b_cites, a_cites = set(CITATION.findall(src)), set(CITATION.findall(back))
    print(f"words {len(src.split())} -> {len(back.split())}")
    print(f"citations before={sorted(b_cites)} after={sorted(a_cites)}")
    print(f"dropped={sorted(b_cites - a_cites) or '-'} invented={sorted(a_cites - b_cites) or '-'}")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    Path(str(out) + "_zh.txt").write_text(zh, encoding="utf-8")
    Path(str(out) + "_en.md").write_text(back, encoding="utf-8")
    print("written", str(out) + "_zh.txt", "and", str(out) + "_en.md")


if __name__ == "__main__":
    main()
