"""One import surface for the UI: A (retrieval) -> B (draft) -> C (rewrite + citation guard).

app.py only talks to this file, so the three modules stay exactly as their owners wrote them.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
for sub in ("task_a", "task_b", "integration"):
    path = str(ROOT / sub)
    if path not in sys.path:
        sys.path.insert(0, path)

OUTPUTS = ROOT / "integration" / "outputs"
EVIDENCE = ROOT / "evidence"
CITATION = re.compile(r"\[(P\d+)\]")


def load_env() -> None:
    """Load .env from the repo root into os.environ (python-dotenv if present, else a tiny parser)."""
    env = ROOT / ".env"
    try:
        from dotenv import load_dotenv
        load_dotenv(env, override=False)
        return
    except ImportError:
        pass
    if env.is_file():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                name, value = line.split("=", 1)
                os.environ.setdefault(name.strip(), value.strip().strip('"').strip("'"))


def has_key() -> bool:
    return bool(os.getenv("OPENAI_API_KEY", "").strip())


# ----------------------------------------------------------------------- A
def run_a(topic: str, venue: str, limit: int = 5, source: str = "auto",
          year_from: int | None = None, year_to: int | None = None) -> dict:
    """Always returns {"papers", "warnings", "error"}; never raises."""
    from paper_search import SearchError, search
    try:
        report = search(topic, venue, limit, source=source, year_from=year_from, year_to=year_to)
    except (SearchError, ValueError) as exc:
        return {"papers": [], "warnings": [str(exc)], "error": True}
    report.setdefault("warnings", [])
    report["error"] = False
    return report


def offline_papers() -> list[dict]:
    path = ROOT / "task_a" / "examples" / "papers_for_b.json"
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    return data.get("papers", []) if isinstance(data, dict) else data


# ----------------------------------------------------------------------- B
def run_b(papers: list[dict], topic: str, model: str | None = None) -> tuple[dict, str]:
    """Raises draft_generator.DraftError with a readable message on any failure."""
    from draft_generator import (DraftError, fetch_response, normalize_papers, parse_response,
                                 render_markdown, response_payload, validate_draft)
    if not papers:
        raise DraftError("A returned no papers; refusing to draft without evidence.")
    model = model or os.getenv("OPENAI_MODEL") or "gpt-4.1-mini"
    key = os.getenv("OPENAI_API_KEY", "").strip()
    if not key:
        raise DraftError("OPENAI_API_KEY is not set (put it in .env).")
    papers_map = normalize_papers(papers)
    draft = validate_draft(parse_response(fetch_response(
        response_payload(model, topic, papers_map), key)), papers_map)
    return draft, render_markdown(draft)


# ----------------------------------------------------------------------- C
def run_c(sections: dict, k: int = 3, skip_paraphrase: bool = False, log=print):
    """Three-stage rewrite. Returns (final_sections, report, stages)."""
    import c_para_rewrite, c_paraphrase, c_pipeline, c_scrub
    model = os.getenv("PARA_MODEL")
    if model:  # the C scripts read PARA_MODEL at import time; apply UI changes on every run
        for mod in (c_paraphrase, c_scrub, c_para_rewrite):
            mod.MODEL = model
    return c_pipeline.run(sections, k=k, skip_paraphrase=skip_paraphrase, log=log)


def render_sections(sections: dict) -> str:
    return "\n\n".join(f"## {name}\n{text}" for name, text in sections.items())


def parse_sections(markdown: str) -> dict:
    """Inverse of render_sections, for the saved C outputs (## Heading blocks)."""
    out, name, buf = {}, None, []
    for line in markdown.splitlines():
        if line.startswith("## "):
            if name:
                out[name] = "\n".join(buf).strip()
            name, buf = line[3:].strip(), []
        elif name:
            buf.append(line)
    if name:
        out[name] = "\n".join(buf).strip()
    return out


def citation_report(before: dict, after: dict) -> dict:
    rows = {}
    for name in before:
        cb = sorted(CITATION.findall(before[name]))
        ca = sorted(CITATION.findall(after.get(name, "")))
        rows[name] = {"words_before": len(before[name].split()),
                      "words_after": len(after.get(name, "").split()),
                      "citations_before": len(cb), "citations_after": len(ca), "match": cb == ca}
    return rows


# ------------------------------------------------------------------- saved
def saved_run() -> dict:
    """The run recorded in integration/outputs (used for demo / no-key mode)."""
    papers = json.loads((OUTPUTS / "01_papers.json").read_text(encoding="utf-8"))
    draft = json.loads((OUTPUTS / "02_draft.json").read_text(encoding="utf-8"))
    final = parse_sections((OUTPUTS / "C_final_after.md").read_text(encoding="utf-8"))
    return {"papers": papers, "draft": draft,
            "draft_md": (OUTPUTS / "02_draft.md").read_text(encoding="utf-8"),
            "final": final}


# Recorded GPTZero scans (Advanced Scan, Model 5.0b). See evidence/CAPTIONS.md.
GPTZERO_EVIDENCE = [
    {"stage": "After stage 1 (paraphrase)", "file": "C_para_after.md", "ai": 100,
     "image": "gptzero_100_before.png"},
    {"stage": "After stage 2 (scrub)", "file": "C_scrub2_after.md", "ai": 59,
     "image": "gptzero_59_scrub.png"},
    {"stage": "After stage 3 (paragraph rewrite)", "file": "C_final_after.md", "ai": 21,
     "image": "gptzero_21_final.png"},
]
