"""Bounded HTTPS checks for paper links. Never request arbitrary URLs from a feed."""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime, timezone
from html.parser import HTMLParser
from http.client import HTTPException
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

_HOSTS = {
    "aclanthology.org", "doi.org", "proceedings.mlr.press", "proceedings.neurips.cc",
    "papers.nips.cc", "openaccess.thecvf.com", "openreview.net", "api.openalex.org",
    "www.semanticscholar.org", "www.aclanthology.org", "arxiv.org", "ieeexplore.ieee.org",
    "dl.acm.org", "link.springer.com", "www.proceedings.com", "proceedings.com",
}


def allowed(url):
    parsed = urlsplit(url)
    return parsed.scheme == "https" and parsed.netloc.lower() in _HOSTS


class _Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if allowed(newurl):
            return super().redirect_request(req, fp, code, msg, headers, newurl)
        return None


def fingerprint(text):
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalnum())


class _Titles(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_title = False
        self.text = ""
        self.metadata = []

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.in_title = True
        if tag == "meta":
            fields = dict(attrs)
            if (fields.get("name") or fields.get("property") or "").lower() in (
                "citation_title", "og:title", "dc.title", "twitter:title"
            ):
                self.metadata.append(fields.get("content") or "")

    def handle_data(self, data):
        if self.in_title:
            self.text += data

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False


def check_url(url, title):
    """Check identity as well as HTTP status. Generic login/anti-bot pages fail."""
    try:
        if not allowed(url) or not fingerprint(title):
            return False
        request = Request(url, headers={"User-Agent": "Track5-PaperSearch/1.0"})
        with build_opener(_Redirect).open(request, timeout=5) as response:
            if response.status != 200 or not allowed(response.geturl()):
                return False
            body = response.read(1_500_000).decode("utf-8", errors="replace")
        expected = fingerprint(title)
        if urlsplit(url).hostname == "api.openalex.org":
            data = json.loads(body)
            return (data["id"] == "https://openalex.org/" + url.rsplit("/", 1)[-1]
                    and fingerprint(data["title"]) == expected)
        page = _Titles()
        page.feed(body)
        # Proceedings pages sometimes append the catalogue name to <title>.
        if any(fingerprint(t) == expected for t in page.metadata):
            return True
        return any(fingerprint(t) == expected for t in [page.text] + re.split(r" [|–—-] ", page.text))
    except (HTTPException, OSError, ValueError, TypeError, KeyError, AssertionError):
        return False


def verify_paper(paper):
    """Keep the original publication URL when only its catalogue record resolves."""
    for link in dict.fromkeys([paper["url"], paper["record_url"]]):
        if check_url(link, paper["title"]):
            kind = "catalogue" if paper["source"] != "ACL Anthology" and link == paper["record_url"] else "paper"
            return dict(paper, url=link, link_status="verified_" + kind,
                        checked_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    return None
