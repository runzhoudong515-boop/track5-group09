# Track 5 · Grounded Research Drafts That Don't Read Like AI

Group 09 · SC6117 Data Science Projects in Practice

The system takes a research topic and finds real papers (**A**). It drafts a six-section proposal that cites only those papers (**B**). It then rewrites the draft with a citation guard so that no reference is lost or invented (**C**). Each version is scored on GPTZero, and the scores and screenshots are kept as evidence. Everything runs from one Streamlit page (**D**).

![System flow](docs/flowchart.png)

## 1. Quick start (about 3 minutes)

Requirements: Python 3.10+ and [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
git clone <repo-url> && cd <repo>
uv sync --locked                 # installs exactly the versions in uv.lock
cp .env.example .env             # Windows: copy .env.example .env
# open .env and paste your OPENAI_API_KEY
uv run streamlit run app.py      # opens http://localhost:8501
```

**No key, or no network?** Choose **Saved demo run** in the sidebar. It loads the recorded run from `integration/outputs/` and makes no API calls. This mode is also the backup for the live presentation.

## 2. Using the app

| Step | What you do | What happens |
|---|---|---|
| 1 · Find papers (A) | Enter a topic and venue (ACL / NeurIPS / ICML / CVPR), then **Search**. You can also use the offline example. | The app queries Semantic Scholar and falls back to OpenAlex on HTTP 429. It filters by venue and year and checks every link. Warnings are shown on screen. **If no paper matches, drafting is blocked.** |
| 2 · Draft (B) | **Generate six-section draft** | One Structured Outputs call produces the Abstract, Introduction, Related Work, Methodology, Experiments and Conclusion. A citation outside A's list, or a missing section, raises `DraftError` and stops the step. |
| 3 · Rewrite (C) | **Run C pipeline** (takes 3–5 minutes) | Stage 1 paraphrases ×k, stage 2 scrubs the phrases GPTZero flags, and stage 3 rewrites at paragraph level. If a section's citations drift, that section falls back to the last stage that kept them. The app shows a before/after comparison and the guard table. |
| 4 · GPTZero | Download the text, scan it on gptzero.me, then enter the score | Scores are kept in a table and can be exported as `scores.json`. The recorded evidence (100 → 59 → 21% AI) is shown with screenshots. |

## 3. Configuration (`.env`)

| Variable | Used by | Default |
|---|---|---|
| `OPENAI_API_KEY` | B, C | required for live mode |
| `OPENAI_MODEL` | B (Responses API) | `gpt-4.1-mini` |
| `PARA_MODEL` | C (Chat Completions) | `gpt-4o-mini` |
| `S2_API_KEY` | A (optional; raises the Semantic Scholar rate limit) | none |

Keys are read only from environment variables or `.env`. `.env` and `key.txt` are git-ignored, and no key is stored in the code or the repository history.

## 4. Repository layout

```
app.py               D · Streamlit UI (the only entry point users need)
track5_core.py       D · thin adapter: run_a / run_b / run_c / saved_run
tests/               D · offline end-to-end test (OpenAI mocked)
task_a/paper_search  A · retrieval (stdlib only) + its own tests and examples
task_b/              B · draft_generator.py
integration/         C · c_pipeline.py (run()), stage scripts, keys.py, pipeline_abc.py (CLI)
integration/outputs  recorded run: papers, draft, every C stage
evidence/            GPTZero screenshots + CAPTIONS.md
docs/                flowchart (.dot / .png)
pyproject.toml, uv.lock
```

Command-line alternative, without the UI:

```bash
cd integration
uv run python pipeline_abc.py --offline              # A(example) -> B -> full C
uv run python pipeline_abc.py --topic "retrieval augmented generation hallucination" --venue ACL --limit 3
uv run python pipeline_abc.py --offline --quick      # 1-section smoke test only
```

## 5. Tests

```bash
uv run python -m unittest discover -s tests -v                 # 6 integration tests, no key/network
cd task_a && uv run python -m unittest discover -s tests -v   # 19 retrieval tests
```

The integration tests mock OpenAI and check the following:

- B returns six sections and rejects an empty paper list.
- C removes flagged phrases and **never changes the citation multiset**, even when a stage deletes every citation.
- The saved run passes the citation guard.
- Key lookup works from any working directory.

## 6. Recorded results (GPTZero Advanced Scan, Model 5.0b)

| Text | Words | AI | Screenshot |
|---|---|---|---|
| After C stage 1 (paraphrase) · `C_para_after.md` | 789 | **100%** | `evidence/gptzero_100_before.png` |
| After C stage 2 (scrub) · `C_scrub2_after.md` | 711 | **59%** | `evidence/gptzero_59_scrub.png` |
| After C stage 3 (paragraph rewrite) · `C_final_after.md` | 648 | **21%** (Human 79%) | `evidence/gptzero_21_final.png` |

All 12 citations (P1×5, P2×3, P3×4) survived. Each score comes from a single scan, and a repeat scan of the same text can move by about ±5 points. The raw B draft has no archived scan. Method details are in `integration/README_C.md`.

## 7. Integration issues found and fixed (D)

| # | Symptom | Root cause | Fix |
|---|---|---|---|
| D1 | The CLI "A→B→C" demo produced different scores from the reported ones | `pipeline_abc.py` ran a one-pass rewrite of a single section, not the three-stage pipeline behind the GPTZero results | Added `c_pipeline.run()`. The CLI and the UI now call it, and the old path is kept only as `--quick` |
| D2 | C stopped with "no key" when started from another folder | `c_scrub.py` / `c_para_rewrite.py` / `c_backtrans.py` read `key.txt` relative to the current directory | Added a shared `integration/keys.py` (env → `.env` → `key.txt` resolved from the file location). Covered by a test |
| D3 | Changing the C model in the UI had no effect | The C scripts read `PARA_MODEL` once, at import time | `track5_core.run_c` reapplies the model on every run |
| D4 | The evidence table said the 100% scan was the B draft | The screenshot title bar shows `C_para_after.md` | Corrected in `HANDOVER_D.md` and `README_C.md`. Screenshot filenames in `README_C.md` now match `evidence/` |
| D5 | `uv.lock` existed only for A | Each module was developed separately | Added a single root `pyproject.toml` + `uv.lock` (Streamlit, python-dotenv). A, B and C need only the standard library |

## 8. Limitations

- GPTZero scoring is manual, because the free quota is small and there is no API key. The results are single scans, not a distribution.
- C trades some information density for a lower AI score, so read the output once before using it.
- A's venue matching is strict for ACL, NeurIPS, ICML and CVPR and weaker for other venues. Keywords must be in English.
- The Experiments section describes **planned** work. The system does not claim any results.
