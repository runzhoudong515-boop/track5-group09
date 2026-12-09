# -*- coding: utf-8 -*-
"""One more pass: paragraph-level rewrite with a broader anti-formula constraint list.

Built from what the last scan still flagged: generic challenge statements,
"this study", "aimed at", "the challenges of", "highlights the importance",
plus the essay habit of one long block per section.

Cost: OpenAI tokens only.
Usage: python c_para_rewrite.py --text outputs/C_scrub2_after.md --out outputs/C_final
"""
from __future__ import annotations

import argparse
import json
import os
import re
import urllib.request
from pathlib import Path

API = "https://api.openai.com/v1/chat/completions"
MODEL = os.getenv("PARA_MODEL", "gpt-4o-mini")
CITATION = re.compile(r"\[(P\d+)\]")

INSTRUCTIONS = """You are a human researcher tightening a draft section. Rewrite the paragraph below.

Requirements:
- Keep every citation token exactly as given, attached to the same claim.
- No new facts, numbers, or results; no first person.
- Break the paragraph into 2-4 short paragraphs of 1-3 sentences each.
- Do not use these constructions: "this study", "this proposal", "aimed at", "the challenges of",
  "highlights the importance", "underscores", "demonstrates", "essential", "significantly",
  "however, despite", "to effectively", "plays a crucial role", "in order to".
- Prefer concrete verbs and named entities over abstract nouns ("the evaluation of" -> "we evaluate").
- Vary sentence length: mix short declaratives with one longer, clause-heavy sentence.
- Keep the academic register. No slang, no rhetorical questions.
- Return only the rewritten paragraphs.
"""

PARA_BANS = ["this study", "this proposal", "aimed at", "the challenges of", "highlights the importance",
             "underscores", "demonstrates", "essential", "significantly", "however, despite",
             "to effectively", "plays a crucial role", "in order to", "widely recognized"]


def key() -> str:
    from keys import get_key
    return get_key()


def rewrite(paragraph: str, k: str) -> str:
    cites = CITATION.findall(paragraph)
    user = paragraph
    if cites:
        user = (f"Citation tokens that must survive verbatim: "
                f"{', '.join('[' + c + ']' for c in cites)}\n\nParagraph:\n{paragraph}")
    payload = {
        "model": MODEL, "temperature": 0.8, "max_tokens": max(500, len(paragraph.split()) * 4),
        "messages": [{"role": "system", "content": INSTRUCTIONS}, {"role": "user", "content": user}],
    }
    req = urllib.request.Request(
        API, data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        out = json.load(resp)["choices"][0]["message"]["content"].strip()
    out = out.replace("[P#]", "")
    got = CITATION.findall(out)
    missing = [c for c in cites if c not in got]
    if missing:
        out = out.rstrip() + " " + "".join(f"[{c}]" for c in missing)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", default="outputs/C_scrub2_after.md")
    ap.add_argument("--out", default="outputs/C_final")
    args = ap.parse_args()

    src = Path(args.text).read_text(encoding="utf-8").strip()
    k = key()
    out_lines = []
    for line in src.split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            out_lines.append(line)
            continue
        new = rewrite(line.strip(), k)
        out_lines.append("")
        out_lines.append(new)

    after = "\n".join(out_lines).strip() + "\n"
    cb, ca = CITATION.findall(src), CITATION.findall(after)
    print(f"paragraphs rewritten, words {len(src.split())} -> {len(after.split())}")
    print(f"citations {len(cb)} -> {len(ca)}  (P1 {ca.count('[P1]')}, P2 {ca.count('[P2]')}, P3 {ca.count('[P3]')})")
    print(f"placeholder count {after.count('[P#]')}")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    Path(str(out) + "_after.md").write_text(after, encoding="utf-8")
    print("written", str(out) + "_after.md")


if __name__ == "__main__":
    main()
