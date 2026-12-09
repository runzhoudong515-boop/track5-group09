"""Offline end-to-end test of A -> B -> C with the OpenAI API mocked (no key, no network).

Run:  uv run python -m unittest discover -s tests -v
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import track5_core as core  # noqa: E402

SECTIONS = ["Abstract", "Introduction", "Related Work", "Methodology", "Experiments", "Conclusion"]
CITE = re.compile(r"\[P\d+\]")


def fake_draft(ids):
    body = {s: f"{s} text that underscores the need for grounded evaluation [{ids[0]}]. "
               f"A second sentence cites [{ids[-1]}]." for s in SECTIONS}
    return {"title": "T", "research_question": "Q?", "research_gap": "G", "proposed_contribution": "C",
            "sections": body}


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def make_urlopen(ids, drop_cites=False):
    def urlopen(request, timeout=None):
        payload = json.loads(request.data.decode("utf-8"))
        if request.full_url.endswith("/responses"):
            text = json.dumps(fake_draft(ids))
            data = {"status": "completed",
                    "output": [{"type": "message", "content": [{"type": "output_text", "text": text}]}]}
        else:  # chat completions used by C: echo the text back, optionally losing citations
            user = payload["messages"][-1]["content"]
            text = user.split("\n\n", 1)[-1].replace("Paragraph:\n", "").replace("Sentence: ", "")
            text = text.replace("underscores the need", "shows we need")
            if drop_cites:
                text = CITE.sub("", text)
            data = {"choices": [{"message": {"content": text}}]}
        return FakeResponse(json.dumps(data).encode("utf-8"))
    return urlopen


class PipelineTest(unittest.TestCase):
    def setUp(self):
        os.environ["OPENAI_API_KEY"] = "test-key"
        self.papers = core.offline_papers()
        self.ids = [p["id"] for p in self.papers]

    def run_b(self):
        import draft_generator
        with mock.patch.object(draft_generator, "urlopen", make_urlopen(self.ids)):
            return core.run_b(self.papers, "topic", "test-model")

    def test_b_returns_six_sections_with_known_citations(self):
        draft, md = self.run_b()
        self.assertEqual(list(draft["sections"]), SECTIONS)
        self.assertIn("## References", md)

    def test_c_keeps_citations_and_removes_flagged_phrase(self):
        draft, _ = self.run_b()
        with mock.patch("urllib.request.urlopen", make_urlopen(self.ids)):
            final, report, stages = core.run_c(draft["sections"], k=2, log=lambda *_: None)
        self.assertTrue(all(v["match"] for v in report.values()))
        self.assertNotIn("underscores the need", final["Abstract"])
        self.assertEqual(set(stages), {"original", "paraphrase", "scrub", "paragraph"})

    def test_c_guard_never_loses_citations(self):
        # stage 1 deletes every citation (stages 2-3 re-append them); the final multiset must still match
        draft, _ = self.run_b()
        with mock.patch("urllib.request.urlopen", make_urlopen(self.ids, drop_cites=True)):
            final, report, _ = core.run_c(draft["sections"], k=1, log=lambda *_: None)
        for name in SECTIONS:
            self.assertEqual(sorted(CITE.findall(final[name])), sorted(CITE.findall(draft["sections"][name])))

    def test_b_blocks_empty_paper_list(self):
        from draft_generator import DraftError
        with self.assertRaises(DraftError):
            core.run_b([], "topic")

    def test_saved_run_loads_and_citations_match(self):
        saved = core.saved_run()
        report = core.citation_report(saved["draft"]["sections"], saved["final"])
        self.assertEqual(set(report), set(SECTIONS))
        self.assertTrue(all(v["match"] for v in report.values()), report)

    def test_key_lookup_independent_of_cwd(self):
        import keys
        old = os.getcwd()
        try:
            os.chdir("/")
            self.assertEqual(keys.get_key(), "test-key")
        finally:
            os.chdir(old)


if __name__ == "__main__":
    unittest.main()
