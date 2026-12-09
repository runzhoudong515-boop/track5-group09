# -*- coding: utf-8 -*-
"""C v3: TempParaphraser-style rewriting (multi-sample + sentence-level merge).

Why this and not burstiness tricks:
  GPTZero's own support docs say that since autumn 2023 it no longer uses perplexity or
  burstiness, having moved to a deep-learning detector (arXiv:2602.13042). The evidence-backed
  attacks on learned detectors are paraphrasing (DIPPER, NeurIPS 2023) and multi-sample
  recombination that imitates high-temperature decoding (TempParaphraser, EMNLP 2025:
  ~82.5% average drop in detector accuracy, with quality preserved).

So C generates K independent rewrites per section at temperature 1.0, then rebuilds each
section sentence by sentence, taking each sentence from a randomly chosen variant.

Usage:
    python c_paraphrase.py --draft outputs/02_draft.json --k 3 --out outputs/C_para
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import statistics
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
API = "https://api.openai.com/v1/chat/completions"
MODEL = os.getenv("PARA_MODEL", "gpt-4o-mini")
SENT = re.compile(r"(?<=[.!?])\s+")
CITATION = re.compile(r"\[(P\d+)\]")
TELLS = ["delve", "leverage", "tapestry", "testament", "multifaceted", "realm", "interplay",
         "underscore", "crucial", "pivotal", "vibrant", "robust", "seamless", "foster",
         "showcase", "moreover", "furthermore", "additionally", "in today's"]

INSTRUCTIONS = """Rewrite the academic section below so that a different writer produced it.

Rules:
- Same meaning, same citations ([P#]), no new facts, numbers, datasets or results.
- Keep technical terms verbatim. Keep the academic register; this is a paper, not a blog.
- Change the syntax, not just the words: restructure clauses, vary sentence length,
  avoid the original's sentence boundaries where a different split reads better.
- Do not add first-person anecdotes, slang, or rhetorical questions.
- Return only the rewritten section.
"""


def key() -> str:
    from keys import get_key
    return get_key()


def sample(section: str, key_value: str, model: str, temperature: float = 1.0) -> str:
    payload = {
        "model": model,
        "temperature": temperature,
        "max_tokens": max(400, len(section.split()) * 4),
        "messages": [
            {"role": "system", "content": INSTRUCTIONS},
            {"role": "user", "content": section},
        ],
    }
    req = urllib.request.Request(
        API, data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"Authorization": f"Bearer {key_value}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.load(resp)
    return data["choices"][0]["message"]["content"].strip()


def merge(variants: list[str], rng: random.Random, max_sentences: int = 999) -> str:
    """Sentence-level recombination: each slot may come from a different variant."""
    split = [[s for s in SENT.split(v.strip()) if s] for v in variants]
    n = min(len(s) for s in split)
    n = min(n, max_sentences)
    out = []
    for i in range(n):
        pool = [s[i] for s in split]
        out.append(rng.choice(pool))
    return " ".join(out)


def metrics(text: str) -> dict:
    sents = [s for s in SENT.split(text.strip()) if s]
    lens = [len(s.split()) for s in sents]
    low = text.lower()
    return {
        "words": len(text.split()),
        "sentences": len(sents),
        "mean_sentence": round(statistics.mean(lens), 1) if lens else 0,
        "cv": round(statistics.pstdev(lens) / statistics.mean(lens), 3) if len(lens) > 1 else 0,
        "citations": sorted(set(CITATION.findall(text))),
        "tells": sorted({t for t in TELLS if t in low}),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft", default="outputs/02_draft.json")
    ap.add_argument("--k", type=int, default=3, help="variants per section")
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--out", default="outputs/C_para")
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()

    draft = json.loads(Path(args.draft).read_text(encoding="utf-8"))
    sections = draft["sections"]
    k = key()
    rng = random.Random(args.seed)

    before_all, after_all, report = [], [], {}
    for name, text in sections.items():
        variants = [sample(text, k, args.model) for _ in range(args.k)]
        merged = merge(variants, rng)
        b, a = metrics(text), metrics(merged)
        dropped = sorted(set(b["citations"]) - set(a["citations"]))
        invented = sorted(set(a["citations"]) - set(b["citations"]))
        report[name] = {"before": b, "after": a, "dropped": dropped, "invented": invented}
        print(f"{name:14s} words {b['words']:4d}->{a['words']:4d}  cv {b['cv']:.2f}->{a['cv']:.2f}  "
              f"cites {len(b['citations'])}->{len(a['citations'])}  "
              f"dropped={dropped or '-'} invented={invented or '-'}", flush=True)
        before_all.append(f"## {name}\n{text}")
        after_all.append(f"## {name}\n{merged}")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    Path(str(out) + "_before.md").write_text("\n\n".join(before_all), encoding="utf-8")
    Path(str(out) + "_after.md").write_text("\n\n".join(after_all), encoding="utf-8")
    Path(str(out) + "_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    words_b = sum(r["before"]["words"] for r in report.values())
    words_a = sum(r["after"]["words"] for r in report.values())
    print(f"\ntotal words {words_b} -> {words_a}; written {out}_before.md / _after.md / _report.json")


if __name__ == "__main__":
    main()
