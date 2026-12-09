# -*- coding: utf-8 -*-
"""C: the full rewrite pipeline that reached Human 79% on GPTZero Model 5.0b.

Stages (each keeps citations, no new facts):
  1. paraphrase  - K independent rewrites at temperature 1.0, recombined per sentence
  2. scrub       - rewrite only sentences carrying formulaic "AI pattern" phrases
  3. paragraphs  - break long blocks into short paragraphs, broaden the banned list

Measured progression on the same draft (GPTZero Advanced Scan, Model 5.0b):
  B draft                  100% AI
  + paraphrase             100% AI
  + scrub (fixed cites)     59% AI  / 41% human
  + paragraph rewrite       21% AI  / 79% human

Usage:
    python c_pipeline.py --draft outputs/02_draft.json --out outputs/C_final
"""
from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path

import c_para_rewrite
import c_paraphrase
import c_scrub

CITATION = re.compile(r"\[(P\d+)\]")
SENT = re.compile(r"(?<=[.!?])\s+")


def paraphrase_sections(sections: dict, k: int) -> dict:
    key = c_paraphrase.key()
    rng = random.Random(7)
    out = {}
    for name, text in sections.items():
        variants = [c_paraphrase.sample(text, key, c_paraphrase.MODEL) for _ in range(k)]
        out[name] = c_paraphrase.merge(variants, rng)
        print(f"  paraphrase {name}: {len(text.split())} -> {len(out[name].split())} words", flush=True)
    return out


def scrub_sections(sections: dict) -> dict:
    key = c_scrub.key()
    out = {}
    for name, text in sections.items():
        sents = [s for s in SENT.split(text.strip()) if s]
        rebuilt = []
        for s in sents:
            low = s.lower()
            if any(p in low for p in c_scrub.PATTERNS):
                rebuilt.append(c_scrub.rewrite_sentence(s, key))
            else:
                rebuilt.append(s)
        out[name] = " ".join(rebuilt)
        print(f"  scrub {name}: {len(text.split())} -> {len(out[name].split())} words", flush=True)
    return out


def paragraph_sections(sections: dict) -> dict:
    key = c_para_rewrite.key()
    out = {}
    for name, text in sections.items():
        out[name] = c_para_rewrite.rewrite(text, key)
        print(f"  paragraphs {name}: {len(text.split())} -> {len(out[name].split())} words", flush=True)
    return out


def guard(before: dict, after: dict) -> dict:
    report = {}
    for name in before:
        cb = sorted(CITATION.findall(before[name]))
        ca = sorted(CITATION.findall(after[name]))
        report[name] = {
            "words_before": len(before[name].split()),
            "words_after": len(after[name].split()),
            "citations_before": len(cb),
            "citations_after": len(ca),
            "match": cb == ca,
        }
    return report


def _same_cites(a: str, b: str) -> bool:
    return sorted(CITATION.findall(a)) == sorted(CITATION.findall(b))


def run(sections: dict, k: int = 3, skip_paraphrase: bool = False, log=print) -> tuple[dict, dict, dict]:
    """Importable entry point (used by app.py and pipeline_abc.py).

    Returns (final_sections, report, stages) where stages holds every intermediate version.
    Any section whose citation multiset drifts falls back to the latest stage that kept it.
    """
    log("stage 1: multi-sample paraphrase" + (" (skipped)" if skip_paraphrase else ""))
    s1 = dict(sections) if skip_paraphrase else paraphrase_sections(sections, k)
    log("stage 2: pattern scrub")
    s2 = scrub_sections(s1)
    log("stage 3: paragraph rewrite")
    s3 = paragraph_sections(s2)

    final = {}
    for name in sections:
        for label, version in (("stage 3", s3), ("stage 2", s2), ("stage 1", s1)):
            if _same_cites(sections[name], version[name]):
                final[name] = version[name]
                if label != "stage 3":
                    log(f"  reverted {name} to {label} (citations drifted later)")
                break
        else:
            final[name] = sections[name]
            log(f"  reverted {name} to the original (citations drifted everywhere)")

    report = guard(sections, final)
    return final, report, {"original": sections, "paraphrase": s1, "scrub": s2, "paragraph": s3}


def render(sections: dict) -> str:
    return "\n\n".join(f"## {name}\n{text}" for name, text in sections.items())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft", default="outputs/02_draft.json")
    ap.add_argument("--out", default="outputs/C_final")
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--skip-paraphrase", action="store_true")
    args = ap.parse_args()

    sections = json.loads(Path(args.draft).read_text(encoding="utf-8"))["sections"]
    final, report, _ = run(sections, args.k, args.skip_paraphrase)
    ok = all(v["match"] for v in report.values())
    print("\ncitation check:", "PASS" if ok else "FAIL")
    for name, v in report.items():
        print(f"  {name:14s} {v['words_before']:4d}->{v['words_after']:4d} words, "
              f"cites {v['citations_before']}->{v['citations_after']}")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    Path(str(out) + "_after.md").write_text(render(final), encoding="utf-8")
    Path(str(out) + "_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\nwritten", str(out) + "_after.md", "and _report.json")
    if not ok:
        raise SystemExit("citation mismatch - do not submit this output")


if __name__ == "__main__":
    main()
