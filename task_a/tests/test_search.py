"""All tests run offline, including simulated API failures and link checks."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from paper_search import SearchError, search, search_papers
from paper_search.__main__ import main
from paper_search.links import allowed, check_url, verify_paper
from paper_search.providers import _abstract, _landing, _semantic, fetch

S2 = dict(paperId="a" * 40, title="Example translation study", abstract="Machine translation.",
          venue="ACL", year=2023, authors=[{"name": "Test Author"}],
          externalIds={"DOI": "10.18653/v1/2023.acl-long.1"})
OA = dict(id="https://openalex.org/W1", title="Translation models", publication_year=2023,
          authorships=[], abstract_inverted_index={"translation": [1], "Machine": [0]},
          primary_location={"raw_source_name": "ACL"})


class SearchTests(unittest.TestCase):
    def test_demo_contract_and_filters(self):
        with patch("paper_search.providers.fetch", side_effect=AssertionError), \
                patch("paper_search.verify_paper", side_effect=AssertionError):
            result = search_papers("machine translation", "ACL 2023", 6, source="demo")
        self.assertEqual(len(result), 6)
        self.assertEqual([p["id"] for p in result], [f"P{i}" for i in range(1, 7)])
        for paper in result:
            for field in ("title", "abstract", "url", "source", "venue_raw", "doi", "authors"):
                self.assertTrue(paper[field])
            self.assertEqual(paper["link_status"], "unchecked")
        self.assertEqual(search_papers("machine translation", "ICML", source="demo"), [])

    def test_two_term_false_positive(self):
        self.assertEqual(search_papers("machine vision", "ACL", source="demo"), [])

    def test_edition_is_a_hard_filter(self):
        self.assertEqual(search_papers("machine translation", "ACL 2024", source="demo"), [])
        with self.assertRaises(ValueError):
            search("translation", "ACL 2024", year_to=2023)
        with self.assertRaises(ValueError):
            search("translation", "ACL'24")

    def test_bad_inputs_before_network(self):
        for args in [dict(topic="  "), dict(venue=""), dict(limit=0), dict(limit=True),
                     dict(limit=21), dict(source="fake"), dict(year_from=2023, year_to=2018)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                search(**dict({"topic": "translation", "venue": "ACL"}, **args))

    @patch("paper_search.providers.fetch")
    def test_rate_limit_fallback(self, get):
        get.side_effect = [SearchError("HTTP 429"), {"results": [OA]}]
        report = search("machine translation", "ACL", 1, year_from=2022, year_to=2024, verify=False)
        self.assertEqual(report["providers"], ["openalex"])
        self.assertIn("429", report["warnings"][1])
        self.assertEqual(report["papers"][0]["abstract"], "Machine translation")
        self.assertIsNone(report["papers"][0]["publication_url"])
        filters = get.call_args_list[1].args[1]["filter"]
        self.assertIn("primary_location.source.id:S4393915740", filters)
        self.assertIn("from_publication_date:2022-01-01", filters)

    @patch("paper_search.providers.fetch")
    def test_deduplicate_across_sources(self, get):
        get.side_effect = [{"data": [S2]}, {"results": [
            dict(OA, title="EXAMPLE TRANSLATION STUDY!"),
            dict(OA, doi="https://doi.org/10.18653/v1/2023.ACL-long.1"), OA]}]
        r = search("translation", "ACL", 3, verify=False)
        self.assertEqual([p["source"] for p in r["papers"]], ["Semantic Scholar", "OpenAlex"])
        self.assertEqual(r["rejected"]["duplicate"], 2)

    @patch("paper_search.providers.fetch")
    def test_reject_missing_fields_wrong_venue_and_wrong_year(self, get):
        get.return_value = {"data": [dict(S2, abstract=None), dict(S2, venue="NAACL"),
                                     dict(S2, year=2018, externalIds={}), None, S2]}
        r = search("translation", "ACL", 1, year_from=2020, source="semantic", verify=False)
        self.assertEqual(len(r["papers"]), 1)
        self.assertEqual(r["rejected"], {"incomplete": 1, "venue": 1, "year": 1, "malformed": 1})

    @patch("paper_search.providers.fetch")
    def test_empty_is_distinct_from_outage(self, get):
        get.return_value = {"total": 0}
        self.assertEqual(search_papers("rare", "ACL", source="semantic"), [])
        get.side_effect = SearchError("timeout")
        with self.assertRaisesRegex(SearchError, "No catalogue"):
            search("rare", "ACL")

    @patch("paper_search.providers.fetch")
    @patch("paper_search.verify_paper", return_value=None)
    def test_do_not_export_unverified_rows(self, verify, get):
        get.return_value = {"data": [S2]}
        r = search("translation", "ACL", source="semantic")
        self.assertEqual(r["papers"], [])
        self.assertEqual(r["rejected"]["unverified"], 1)

    def test_no_venue_conflicts(self):
        for fields in [dict(publicationVenue={"name": "Findings of ACL"}),
                       dict(publicationVenue={"name": "ICML"}),
                       dict(externalIds={"DOI": "10.18653/v1/2023.findings-acl.10"})]:
            with self.assertRaises(ValueError):
                _semantic(dict(S2, **fields))

    def test_openalex_positions_and_urls(self):
        self.assertEqual(_abstract({"a": [0, 2], "b": [1]}), "a b a")
        self.assertEqual(_abstract({"missing": [1]}), "")
        self.assertEqual(_landing(None, "http://proceedings.mlr.press/v97/you19b/you19b.pdf", ""),
                         "https://proceedings.mlr.press/v97/you19b.html")
        self.assertEqual(_landing(None, "https://localhost/test", "record"), "record")

    def test_cli_files_and_exit_codes(self):
        with tempfile.TemporaryDirectory() as directory, redirect_stderr(io.StringIO()), \
                redirect_stdout(io.StringIO()):
            out = Path(directory) / "out.json"
            report = Path(directory) / "report.json"
            args = ["--venue", "ACL", "--source", "demo", "-o", str(out), "--report", str(report)]
            self.assertEqual(main(["machine translation"] + args), 0)
            self.assertEqual(json.loads(out.read_text()), json.loads(report.read_text())["papers"])
            self.assertEqual(main(["machine vision"] + args), 1)
            self.assertEqual(json.loads(out.read_text()), [])
            self.assertEqual(main([" "] + args), 2)


class LinkTests(unittest.TestCase):
    def test_allowed_hosts(self):
        for url in ("https://127.0.0.1/", "http://doi.org/", "https://doi.org.evil.test/",
                    "https://doi.org@localhost", "file:///etc/passwd"):
            self.assertFalse(allowed(url))

    @patch("paper_search.links.build_opener")
    def test_http_200_alone_is_not_proof(self, opener):
        url = "https://aclanthology.org/2023.acl-long.10/"
        response = opener.return_value.open.return_value.__enter__.return_value
        response.status = 200
        response.geturl.return_value = url
        response.read.return_value = b"<title>Please sign in</title>"
        self.assertFalse(check_url(url, "Title A"))
        response.read.return_value = b'<meta name="citation_title" content="Title A">'
        self.assertTrue(check_url(url, "Title A"))

    @patch("paper_search.links.check_url", side_effect=[False, True])
    def test_catalogue_fallback_is_labelled(self, check):
        paper = _semantic(S2)
        result = verify_paper(dict(paper, publication_url=paper["url"]))
        self.assertEqual(result["link_status"], "verified_catalogue")
        self.assertEqual(result["url"], paper["record_url"])
        self.assertEqual(result["publication_url"], paper["url"])

    @patch("paper_search.providers.build_opener")
    def test_no_key_in_error(self, opener):
        opener.return_value.open.side_effect = HTTPError("https://example.org/?api_key=secret", 429,
                                                         "secret", {}, io.BytesIO())
        with self.assertRaises(SearchError) as caught:
            fetch("https://api.openalex.org/works", {})
        self.assertEqual(str(caught.exception), "HTTP 429")


if __name__ == "__main__":
    unittest.main()
