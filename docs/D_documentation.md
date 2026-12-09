# Interface & Integration (D)

*Section for `Documentation.pdf`. Owner: D (Dong Runzhou).*

## Role

D integrated the three modules (A retrieval, B drafting, C revision) into one Streamlit page and one reproducible repository. D did not rewrite A, B or C. Every call goes through a thin adapter, `track5_core.py`, and each module's owner keeps responsibility for its internals.

## Design

- **One page, four steps:** find papers, draft, rewrite, record GPTZero scores. Each step's result is kept in `st.session_state`. Re-running an earlier step clears everything after it, so the page never shows a draft built from an older paper list.
- **Fail closed:** retrieval with zero papers blocks drafting. A `DraftError` from B is shown on screen and the step stops. When C's citation guard fails, the page shows a red "do not submit" message.
- **Saved demo run:** loads the recorded run from `integration/outputs/` with no API calls. It serves both as the backup for the live presentation and as the no-key mode for reviewers.
- **Manual GPTZero step:** there is no API and the free quota is limited, so scores are entered in a form and exported as `scores.json`. The recorded screenshots are shown next to the form.
- **Secrets:** the key is read only from environment variables or `.env`. `.env` and `key.txt` are git-ignored, and `.env.example` lists the variable names.
- **Reproducibility:** the root `pyproject.toml` and `uv.lock` pin Streamlit and python-dotenv. A, B and C use only the standard library.

## Verification

- 6 offline integration tests with OpenAI mocked (`tests/test_integration.py`), plus A's 19 unit tests.
- The tests cover B's six-section output, B rejecting an empty paper list, C keeping the citation multiset when a stage deletes every citation, the saved run passing the guard, and key lookup from any working directory.
- Live run on D's machine (macOS, Python 3.13 via uv): *to be filled in after the run*.
- Cold start by another member following only the README: *E, to be filled in*.

## Failure cases (D)

| # | Symptom | Root cause | Fix |
|---|---|---|---|
| D1 | The CLI "A→B→C" demo gave different scores from the reported ones | `pipeline_abc.py` revised one section in a single pass, not the three-stage pipeline | Added `c_pipeline.run()`. The CLI and the UI both call it, and the old path is kept only as `--quick` |
| D2 | C exited with "no key" when started from another folder | Three C scripts looked for `key.txt` relative to the current working directory | Added a shared `keys.py` that resolves paths from the file location, with a regression test |

Other integration fixes: the C model chosen in the UI now takes effect (`PARA_MODEL` used to be read only at import), and the evidence labels were corrected (the 100% screenshot is `C_para_after.md`, not the raw B draft).
