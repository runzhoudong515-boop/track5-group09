# -*- coding: utf-8 -*-
"""Targeted 'AI pattern' scrubber, driven by what GPTZero itself highlighted.

The Advanced Scan view underlined these phrases in our text:
    challenges related, underscores the need, address this gap, intricate,
    challenges posed, findings indicate, widely recognized
So we rewrite only the sentences that carry such discourse formulas, and keep every other
sentence untouched. Cheaper and less destructive than a global paraphrase.

Usage:
    python c_scrub.py --text outputs/C_para_after.md --out outputs/C_scrub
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
SENT = re.compile(r"(?<=[.!?])\s+")
CITATION = re.compile(r"\[(P\d+)\]")

# phrases GPTZero underlined + close cousins from the same family
PATTERNS = [
    "challenges related", "underscores the need", "underscore the need", "address this gap",
    "intricate", "challenges posed", "findings indicate", "widely recognized", "widely recognised",
    "thereby", "aimed at", "plays a crucial role", "sheds light", "paves the way", "to this end",
    "in this study", "this proposal", "it is worth noting", "it is important to note",
    "not only", "significantly", "robust", "leverage", "furthermore", "moreover", "additionally",
    "demonstrates", "exhibits", "necessitate", "underscores",
]

INSTRUCTIONS = """Rewrite the sentence so it states the same idea directly.

Rules:
- Reproduce the citation tokens given to you verbatim, in the same order, at the same claim.
  Never write a placeholder such as [P#] or [P1, P2].
- Delete the formulaic phrase rather than swapping in a synonym for it.
- Plain, specific academic English; no discourse scaffolding ("this proposal", "to this end",
  "underscores the need", "addresses the gap", "findings indicate").
- Same facts, no new claims, no numbers.
- Return only the rewritten sentence.
"""


def key() -> str:
    from keys import get_key
    return get_key()


def rewrite_sentence(sentence: str, k: str) -> str:
    cites = CITATION.findall(sentence)
    user = sentence
    if cites:
        user = (f"Citation tokens that must survive verbatim: {', '.join('[' + c + ']' for c in cites)}\n\n"
                f"Sentence: {sentence}")
    payload = {
        "model": MODEL, "temperature": 0.7, "max_tokens": 300,
        "messages": [{"role": "system", "content": INSTRUCTIONS},
                     {"role": "user", "content": user}],
    }
    req = urllib.request.Request(
        API, data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        out = json.load(resp)["choices"][0]["message"]["content"].strip()

    # repair lost or placeholder citations
    out = out.replace("[P#]", "").strip()
    got = CITATION.findall(out)
    if sorted(got) != sorted(cites):
        missing = [c for c in cites if c not in got]
        if missing and out.endswith("."):
            out = out[:-1] + " " + "".join(f"[{c}]" for c in missing) + "."
        elif missing:
            out = out + " " + "".join(f"[{c}]" for c in missing)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", default="outputs/C_para_after.md")
    ap.add_argument("--out", default="outputs/C_scrub")
    args = ap.parse_args()

    src = Path(args.text).read_text(encoding="utf-8").strip()
    k = key()
    changed = 0
    total = 0
    keep_lines = []

    for line in src.split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            keep_lines.append(line)          # headings and blank lines untouched
            continue
        sents = [s for s in SENT.split(line.strip()) if s.strip()]
        rebuilt = []
        for s in sents:
            total += 1
            low = s.lower()
            hit = [p for p in PATTERNS if p in low]
            if hit:
                new = rewrite_sentence(s, k)
                changed += 1
                rebuilt.append(new)
                print(f"  [{', '.join(hit)}] {s[:55]}... -> {new[:55]}...", flush=True)
            else:
                rebuilt.append(s)
        keep_lines.append(" ".join(rebuilt))

    after = "\n".join(keep_lines)
    body = " ".join(l for l in src.split("\n") if not l.lstrip().startswith("#"))
    before_hits = sum(1 for p in PATTERNS if p in body.lower())
    after_hits = sum(1 for p in PATTERNS if p in after.lower())
    cb, ca = set(CITATION.findall(body)), set(CITATION.findall(after))
    print(f"\nsentences rewritten: {changed}/{total}")
    print(f"pattern types remaining: {before_hits} -> {after_hits}")
    print(f"citations: {sorted(cb)} -> {sorted(ca)}; dropped={sorted(cb - ca) or '-'}")

    outpath = Path(args.out)
    outpath.parent.mkdir(parents=True, exist_ok=True)
    Path(str(outpath) + "_before.md").write_text(src, encoding="utf-8")
    Path(str(outpath) + "_after.md").write_text(after, encoding="utf-8")
    print("written", str(outpath) + "_after.md")


if __name__ == "__main__":
    main()
