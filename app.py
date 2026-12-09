"""Track 5 · Research draft that doesn't read like AI — one-page UI (D).

Run:  uv sync  &&  uv run streamlit run app.py
"""
from __future__ import annotations

import json
import os
from datetime import datetime

import streamlit as st

import track5_core as core

core.load_env()
st.set_page_config(page_title="Track 5 · Grounded Draft Studio", page_icon="📝", layout="wide")

SS = st.session_state
for name, default in (("papers", None), ("warnings", []), ("draft", None), ("draft_md", ""),
                      ("final", None), ("report", None), ("stages", None), ("scores", []),
                      ("topic", "retrieval augmented generation hallucination")):
    SS.setdefault(name, default)


def reset_from(step: str) -> None:
    """Changing an earlier step invalidates everything after it."""
    order = ["papers", "draft", "final"]
    for key in order[order.index(step):]:
        SS[key] = None
    if step in ("papers", "draft"):
        SS.draft_md, SS.report, SS.stages = "", None, None


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.header("Settings")
    mode = st.radio("Mode", ["Live (A → B → C)", "Saved demo run"],
                    help="Saved demo run loads integration/outputs — no key, no network. Use it as the presentation backup.")
    st.caption("OpenAI key: " + ("✅ loaded from environment / .env" if core.has_key() else "❌ not set — live B/C disabled"))
    model_b = st.text_input("Draft model (B, OPENAI_MODEL)", os.getenv("OPENAI_MODEL", "gpt-4.1-mini"))
    model_c = st.text_input("Rewrite model (C, PARA_MODEL)", os.getenv("PARA_MODEL", "gpt-4o-mini"))
    k = st.slider("C stage 1: paraphrase samples (k)", 1, 5, 3)
    skip_para = st.checkbox("Skip C stage 1 (faster, cheaper)", value=False)
    st.divider()
    if st.button("Reset everything"):
        for key in list(SS.keys()):
            del SS[key]
        st.rerun()

os.environ["OPENAI_MODEL"] = model_b
os.environ["PARA_MODEL"] = model_c

st.title("📝 Grounded research draft → GPTZero → revision")
st.caption("A finds real papers · B drafts six sections citing only those papers · "
           "C rewrites with a citation guard · GPTZero scores are recorded by hand.")

if mode == "Saved demo run" and SS.papers is None:
    saved = core.saved_run()
    SS.papers, SS.draft, SS.draft_md, SS.final = saved["papers"], saved["draft"], saved["draft_md"], saved["final"]
    SS.report = core.citation_report(SS.draft["sections"], SS.final)
    SS.warnings = ["Saved run loaded from integration/outputs (no live calls)."]

# ------------------------------------------------------------------- step 1
st.header("1 · Find papers (A)")
c1, c2, c3, c4 = st.columns([4, 2, 1, 2])
topic = c1.text_input("Research topic (short English keywords)", SS.topic)
venue = c2.selectbox("Venue", ["ACL", "NeurIPS", "ICML", "CVPR"])
limit = c3.number_input("Papers", 1, 20, 3)
source = c4.selectbox("Source", ["auto", "semantic", "openalex", "demo"],
                      help="auto = Semantic Scholar, falls back to OpenAlex on HTTP 429. demo = 6 bundled ACL papers.")
b1, b2, _ = st.columns([1, 1, 4])
if b1.button("Search", type="primary", disabled=mode != "Live (A → B → C)"):
    SS.topic = topic
    reset_from("papers")
    with st.spinner("Searching Semantic Scholar / OpenAlex and checking links…"):
        result = core.run_a(topic, venue, int(limit), source=source)
    SS.papers, SS.warnings = result["papers"], result["warnings"]
if b2.button("Use offline example", disabled=mode != "Live (A → B → C)"):
    reset_from("papers")
    SS.papers, SS.warnings = core.offline_papers(), ["Offline example: task_a/examples/papers_for_b.json"]

for w in SS.warnings:
    st.warning(w)
if SS.papers is not None:
    if not SS.papers:
        st.error("No papers matched. Drafting is blocked — try broader keywords or another venue.")
    else:
        verified = sum(p.get("link_status") == "verified_paper" for p in SS.papers)
        st.success(f"{len(SS.papers)} papers · {verified} with verified paper links")
        st.dataframe(
            [{"id": p["id"], "year": p.get("year"), "venue": p.get("venue"), "title": p["title"],
              "link": p["url"], "link status": p.get("link_status")} for p in SS.papers],
            column_config={"link": st.column_config.LinkColumn("link")},
            hide_index=True, width="stretch")
        for p in SS.papers:
            with st.expander(f"[{p['id']}] {p['title']}"):
                st.write(p.get("abstract", ""))

# ------------------------------------------------------------------- step 2
st.header("2 · Generate grounded draft (B)")
can_draft = bool(SS.papers) and mode == "Live (A → B → C)" and core.has_key()
if st.button("Generate six-section draft", type="primary", disabled=not can_draft):
    reset_from("draft")
    from draft_generator import DraftError
    try:
        with st.spinner("Drafting (one Structured Outputs call, ~20–60 s)…"):
            SS.draft, SS.draft_md = core.run_b(SS.papers, SS.topic, model_b)
    except DraftError as exc:
        st.error(f"Draft failed: {exc}")
if mode == "Live (A → B → C)" and SS.papers and not core.has_key():
    st.info("Set OPENAI_API_KEY in .env to enable live drafting, or switch to “Saved demo run”.")

if SS.draft:
    d = SS.draft
    st.markdown(f"**{d['title']}**")
    st.markdown(f"**Research question** — {d['research_question']}")
    tabs = st.tabs(list(d["sections"].keys()) + ["References", "Markdown"])
    for tab, (name, body) in zip(tabs, d["sections"].items()):
        with tab:
            if name == "Experiments":
                st.caption("Status: planned — no results are claimed.")
            st.write(body)
    with tabs[-2]:
        for pid, ref in d.get("references", {}).items():
            st.markdown(f"- **[{pid}]** {ref['title']} — {ref['url']}")
    with tabs[-1]:
        st.download_button("Download draft.md", SS.draft_md, "02_draft.md")
        st.code(SS.draft_md, language="markdown")

# ------------------------------------------------------------------- step 3
st.header("3 · Rewrite with citation guard (C)")
can_rewrite = bool(SS.draft) and mode == "Live (A → B → C)" and core.has_key()
st.caption("Stage 1 paraphrase ×k → stage 2 scrub GPTZero-flagged phrases → stage 3 paragraph rewrite. "
           "A section whose citations drift falls back to the last safe stage. Typically 3–5 minutes.")
if st.button("Run C pipeline", type="primary", disabled=not can_rewrite):
    with st.status("Running C…", expanded=True) as status:
        try:
            SS.final, SS.report, SS.stages = core.run_c(
                SS.draft["sections"], k=k, skip_paraphrase=skip_para, log=st.write)
            status.update(label="C finished", state="complete")
        except SystemExit as exc:          # C scripts exit on a missing key
            status.update(label=f"C stopped: {exc}", state="error")
        except Exception as exc:           # network / API errors: show, don't crash
            status.update(label=f"C failed: {type(exc).__name__}: {exc}", state="error")

if SS.final:
    ok = all(v["match"] for v in SS.report.values())
    (st.success if ok else st.error)(
        "Citation check PASS — every section keeps exactly the same [P#] citations."
        if ok else "Citation check FAIL — do not submit this output.")
    st.dataframe([{"section": n, **v} for n, v in SS.report.items()], hide_index=True, width="stretch")
    section = st.selectbox("Compare section", list(SS.final.keys()))
    left, right = st.columns(2)
    left.subheader("Before (B draft)")
    left.write(SS.draft["sections"][section])
    right.subheader("After (C)")
    right.write(SS.final[section])
    final_md = core.render_sections(SS.final)
    st.download_button("Download revised text (paste into GPTZero)", final_md, "C_final_after.md")

# ------------------------------------------------------------------- step 4
st.header("4 · GPTZero scores")
st.caption("GPTZero is scored manually on gptzero.me (Advanced Scan). Paste each text, record the result here.")
with st.form("score", clear_on_submit=True):
    f1, f2, f3, f4 = st.columns([3, 1, 1, 1])
    label = f1.text_input("What was scanned", "C final (this run)")
    ai = f2.number_input("AI %", 0, 100, 50)
    mixed = f3.number_input("Mixed %", 0, 100, 0)
    model_v = f4.text_input("GPTZero model", "5.0b")
    if st.form_submit_button("Add score"):
        SS.scores.append({"scanned": label, "AI %": ai, "Mixed %": mixed, "Human %": max(0, 100 - ai - mixed),
                          "model": model_v, "time": datetime.now().strftime("%Y-%m-%d %H:%M")})
if SS.scores:
    st.dataframe(SS.scores, hide_index=True, width="stretch")
    st.download_button("Download scores.json", json.dumps(SS.scores, indent=2), "scores.json")

with st.expander("Recorded evidence from our run (100% → 59% → 21% AI)", expanded=mode == "Saved demo run"):
    cols = st.columns(3)
    for col, ev in zip(cols, core.GPTZERO_EVIDENCE):
        col.metric(ev["stage"], f"AI {ev['ai']}%")
        col.caption(f"Scanned: integration/outputs/{ev['file']}")
        img = core.EVIDENCE / ev["image"]
        if img.is_file():
            col.image(str(img))
    st.caption("Single scans; the same text can move ±5 points between scans. "
               "The raw B draft (02_draft.md) was not scanned separately.")
