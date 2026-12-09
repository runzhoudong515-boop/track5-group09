# -*- coding: utf-8 -*-
"""A -> B -> C integration built on the team's actual task_a / task_b code.

  A  task_a/paper_search   live retrieval (Semantic Scholar, OpenAlex fallback)
  B  task_b/draft_generator  six-section grounded draft (Structured Outputs)
  C  c_pipeline.run          three-stage rewrite (paraphrase -> scrub -> paragraph) + citation guard
                            (--quick keeps the old one-section rewrite for a fast smoke test)

Usage (run from this folder):
    $env:OPENAI_API_KEY = 'sk-...'
    python pipeline_abc.py --topic "retrieval augmented generation hallucination" --venue ACL --limit 3
    python pipeline_abc.py --offline            # use task_a/examples/papers_for_b.json

Outputs go to integration/outputs/:
    01_papers.json   A's evidence list (ids P1, P2, ...)
    02_draft.md      B's draft (their renderer, unchanged)
    02_draft.json    B's structured draft
    03_C_after.md    C's final text (all six sections)
    03_C_report.json citation guard per section
    (--quick: 03_before.txt / 04_after.txt / 05_diff.md for one section)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "task_a"))
sys.path.insert(0, str(ROOT / "task_b"))

API = "https://api.openai.com/v1/responses"
DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
CITATION = re.compile(r"\[(P\d+)\]")
BANNED = ["furthermore", "moreover", "additionally", "in conclusion",
          "plays a crucial role", "paves the way", "it is important to note",
          "collectively, these", "rapidly evolving", "paradigm shift"]


# --------------------------------------------------------------------- key
def resolve_key() -> str:
    from keys import get_key
    return get_key()


# ----------------------------------------------------------------------- A
def run_a(topic: str, venue: str, limit: int, offline: bool) -> list[dict]:
    print("\n=== A | literature retrieval (task_a/paper_search) ===")
    if offline:
        path = ROOT / "task_a" / "examples" / "papers_for_b.json"
        papers = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(papers, dict):
            papers = papers.get("papers", [])
        print(f"offline example: {len(papers)} papers from {path.name}")
        return papers

    from paper_search import search
    report = search(topic, venue, limit, source="auto")
    for warning in report.get("warnings", []):
        print(f"  warning: {warning}")
    papers = report["papers"]
    print(f"live: {len(papers)} papers, providers={report.get('providers') or report.get('sources')}")
    for p in papers:
        print(f"  [{p['id']}] {p.get('year')} {p.get('venue')} {p['title'][:60]}")
    return papers


# ----------------------------------------------------------------------- B
def run_b(papers: list[dict], topic: str, model: str, key: str) -> dict:
    print("\n=== B | grounded draft (task_b/draft_generator) ===")
    from draft_generator import (fetch_response, normalize_papers, parse_response,
                                 response_payload, render_markdown, validate_draft)
    papers_map = normalize_papers(papers)
    raw = fetch_response(response_payload(model, topic, papers_map), key)
    draft = validate_draft(parse_response(raw), papers_map)
    words = sum(len(v.split()) for v in draft["sections"].values())
    print(f"draft: {len(draft['sections'])} sections, {words} words, "
          f"citations {sorted(set(CITATION.findall(' '.join(draft['sections'].values()))))}")
    return draft, render_markdown(draft)


# ----------------------------------------------------------------------- C
C_INSTRUCTIONS = (
    "Rewrite the supplied section so it reads like a careful human wrote it, without changing content. "
    "Keep every [P#] citation attached to the same claim; never add or remove one. "
    "Add no new facts, numbers, datasets or results. Vary sentence length deliberately. "
    "Remove formulaic transitions (Furthermore / Moreover / Additionally / In conclusion) and generic "
    "claims (plays a crucial role, paves the way). Avoid three-item lists. "
    "Keep the text grammatical and readable: never introduce typos or broken syntax. "
    "Return only the rewritten prose."
)


def run_c_quick(draft: dict, section: str, allowed: set[str], model: str, key: str) -> tuple[str, str]:
    print(f"\n=== C | revision + guards (section: {section}) ===")
    before = draft["sections"][section].strip()
    payload = {
        "model": model,
        "store": False,
        "instructions": C_INSTRUCTIONS,
        "input": before,
        "max_output_tokens": max(600, len(before.split()) * 3),
    }
    import urllib.request
    req = urllib.request.Request(
        API, data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.load(resp)
    if data.get("status") != "completed":
        raise SystemExit("C: model did not complete the revision")
    after = "\n".join(
        part["text"]
        for item in data.get("output", []) if item.get("type") == "message"
        for part in item.get("content", []) if part.get("type") == "output_text"
    ).strip()

    cb, ca = set(CITATION.findall(before)), set(CITATION.findall(after))
    dropped, invented = sorted(cb - ca), sorted(ca - allowed)
    ratio = len(after.split()) / max(len(before.split()), 1)
    hits = [b for b in BANNED if b in after.lower()]
    print(f"  words       : {len(before.split())} -> {len(after.split())} (ratio {ratio:.2f})")
    print(f"  citations   : dropped={dropped or 'none'} invented={invented or 'none'}")
    print(f"  banned      : {hits or 'none'}")
    if dropped or invented or not 0.6 <= ratio <= 1.4:
        print("  WARNING: this revision violates a guard and should not be submitted as-is")
    return before, after


# -------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", default="retrieval augmented generation hallucination")
    ap.add_argument("--venue", default="ACL")
    ap.add_argument("--limit", type=int, default=3)
    ap.add_argument("--section", default="Abstract")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--quick", action="store_true",
                    help="smoke test: one-pass rewrite of --section only (not the method behind the GPTZero scores)")
    ap.add_argument("--k", type=int, default=3, help="paraphrase samples in C stage 1")
    ap.add_argument("--offline", action="store_true", help="use task_a's packaged example papers")
    ap.add_argument("--outdir", default=str(HERE / "outputs"))
    args = ap.parse_args()

    key = resolve_key()
    os.environ.setdefault("OPENAI_API_KEY", key)   # task_b reads it from the environment
    os.environ.setdefault("OPENAI_MODEL", args.model)

    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)

    papers = run_a(args.topic, args.venue, args.limit, args.offline)
    if not papers:
        raise SystemExit("A returned no papers; stopping instead of drafting from nothing")
    (out / "01_papers.json").write_text(json.dumps(papers, ensure_ascii=False, indent=2), encoding="utf-8")

    draft, markdown = run_b(papers, args.topic, args.model, key)
    (out / "02_draft.json").write_text(json.dumps(draft, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "02_draft.md").write_text(markdown, encoding="utf-8")

    allowed = {p["id"] for p in papers}
    if args.quick:
        before, after = run_c_quick(draft, args.section, allowed, args.model, key)
        (out / "03_before.txt").write_text(before, encoding="utf-8")
        (out / "04_after.txt").write_text(after, encoding="utf-8")
        (out / "05_diff.md").write_text(
            f"# {args.section}: before / after\n\n## Before\n{before}\n\n## After\n{after}\n", encoding="utf-8")
    else:
        print("\n=== C | three-stage rewrite (c_pipeline.run) ===")
        import c_pipeline
        final, report, _ = c_pipeline.run(draft["sections"], k=args.k)
        (out / "03_C_after.md").write_text(c_pipeline.render(final), encoding="utf-8")
        (out / "03_C_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        ok = all(v["match"] for v in report.values())
        print("citation check:", "PASS" if ok else "FAIL")
        if not ok:
            raise SystemExit("C: citation mismatch - do not submit this output")

    print(f"\noutputs written to {out}")


if __name__ == "__main__":
    main()
