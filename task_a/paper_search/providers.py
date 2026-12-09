"""Read publication metadata from official catalogues. No LLM-generated fields."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
from http.client import HTTPException

from .venues import normalize_venue

# Primary source IDs, not publishers. Recheck raw proceedings names in the caller.
OPENALEX_IDS = {
    "ACL": "S4393915740", "ICML": "S4306419644",
    "NeurIPS": "S4363606243", "CVPR": "S4210176548",
}
S2_API = "https://api.semanticscholar.org/graph/v1/paper"
OA_API = "https://api.openalex.org/works"
DEMO = Path(__file__).resolve().parents[1] / "examples" / "acl" / "papers.json"


class SearchError(RuntimeError):
    """No catalogue responded successfully. Never put the key or request URL here."""


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # A cross-origin redirect must never receive an API key.
        return None


def fetch(endpoint, params, *, s2=False):
    headers = {"User-Agent": "Track5-PaperSearch/1.0", "Accept": "application/json"}
    if s2 and os.getenv("S2_API_KEY"):
        headers["x-api-key"] = os.environ["S2_API_KEY"]
    if not s2 and os.getenv("OPENALEX_API_KEY"):
        params = dict(params, api_key=os.environ["OPENALEX_API_KEY"])
    req = Request(endpoint + "?" + urlencode(params), headers=headers)
    try:
        with build_opener(_NoRedirect).open(req, timeout=10) as response:
            data = json.loads(response.read(12_000_000))
        if not isinstance(data, dict):
            raise SearchError("Invalid catalogue response")
        return data
    except HTTPError as e:
        e.close()
        raise SearchError(f"HTTP {e.code}") from None
    except (OSError, HTTPException, ValueError) as e:
        raise SearchError(f"Request failed ({type(e).__name__})") from None


def clean(value):
    return " ".join(value.split()) if isinstance(value, str) else ""


def _doi(value):
    value = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", clean(value), flags=re.I)
    return value if re.fullmatch(r"10\.\d{4,9}/[^\s?#]+", value) else None


def _abstract(index):
    """Restore the publisher's token order from OpenAlex's inverted index."""
    if not isinstance(index, dict) or not index:
        return ""
    positions = sorted((pos, token) for token, offsets in index.items() for pos in offsets)
    if any(type(pos) is not int or pos != i for i, (pos, _) in enumerate(positions)):
        return ""  # Never invent missing words or silently reorder a corrupt index.
    return " ".join(token for _, token in positions)


def _landing(doi, landing, fallback):
    # Prefer the proceedings over a DOI for a merged arXiv record.
    acl = re.fullmatch(r"10\.18653/v1/([a-zA-Z0-9.-]+)", doi or "", re.I)
    if acl:
        article = acl[1]
        if re.fullmatch(r"[a-z]\d{2}-\d+", article):
            article = article.upper()
        return "https://aclanthology.org/" + article + "/"
    parsed = urlsplit(landing)
    if parsed.hostname in {"proceedings.mlr.press", "papers.nips.cc",
                            "proceedings.neurips.cc", "openaccess.thecvf.com",
                            "aclanthology.org", "openreview.net"}:
        url = "https://" + parsed.hostname + parsed.path
        if parsed.hostname == "proceedings.mlr.press":
            url = re.sub(r"/([^/]+)/\1\.pdf$", r"/\1.html", url)
        if parsed.query:
            url += "?" + parsed.query
        return url
    if doi and not doi.lower().startswith("10.48550/arxiv."):
        return f"https://doi.org/{doi}"
    return fallback


def _check_acl(raw, doi, year):
    """An ACL publisher DOI alone does not imply acceptance to the ACL main track."""
    if normalize_venue(raw) != "ACL":
        return
    item = re.match(r"10\.18653/v1/(\d{4})\.(.+)", doi or "", re.I)
    if item and (int(item[1]) != year or not re.fullmatch(r"acl-(long|short)\.\d+", item[2], re.I)):
        raise ValueError("Conflicting ACL proceedings or year")


def _openalex(row):
    pid = clean(row.get("id")).rsplit("/", 1)[-1]
    if not re.fullmatch(r"W\d+", pid):
        raise ValueError("Invalid OpenAlex ID")
    location = row.get("primary_location") or {}
    raw = clean(location.get("raw_source_name")) or clean((location.get("source") or {}).get("display_name"))
    doi = _doi(row.get("doi"))
    _check_acl(raw, doi, row.get("publication_year"))
    record = f"{OA_API}/{pid}"
    authors = [clean((item.get("author") or {}).get("display_name")) for item in row.get("authorships") or []]
    return dict(title=clean(row.get("title")), abstract=_abstract(row.get("abstract_inverted_index")),
                authors=list(filter(None, authors)), year=row.get("publication_year"),
                venue_raw=raw, venue=normalize_venue(raw), doi=doi, source="OpenAlex",
                record_url=record, url=_landing(doi, clean(location.get("landing_page_url")), record))


def _semantic(row):
    pid = clean(row.get("paperId"))
    if not re.fullmatch(r"[0-9a-fA-F]{40}", pid):
        raise ValueError("Invalid Semantic Scholar ID")
    alternate = clean((row.get("publicationVenue") or {}).get("name"))
    raw = clean(row.get("venue")) or alternate
    if alternate and normalize_venue(raw) in OPENALEX_IDS:
        other = normalize_venue(alternate)
        if ((other in OPENALEX_IDS and other != normalize_venue(raw))
                or re.search(r"\b(workshops?|findings|demonstrations|tutorials?|CVPRW)\b", alternate, re.I)):
            raise ValueError("Conflicting publication venues")
    doi = _doi((row.get("externalIds") or {}).get("DOI"))
    _check_acl(raw, doi, row.get("year"))
    record = f"https://www.semanticscholar.org/paper/{pid}"
    authors = [clean(item.get("name")) for item in row.get("authors") or []]
    return dict(title=clean(row.get("title")), abstract=clean(row.get("abstract")),
                authors=list(filter(None, authors)), year=row.get("year"),
                venue_raw=raw, venue=normalize_venue(raw), doi=doi, source="Semantic Scholar",
                record_url=record, url=_landing(doi, "", record))


def candidates(source, topic, venue, minimum, maximum, count):
    """Return normalized candidates and the number of malformed records."""
    if source == "demo":
        try:
            rows = json.loads(DEMO.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise SearchError("Cannot load examples/acl/papers.json") from None
        return [dict(row, record_url=row["url"]) for row in rows], 0
    if source == "semantic":
        params = dict(query=topic, venue=venue, limit=count,
                      fields="title,abstract,authors,year,venue,publicationVenue,externalIds")
        if minimum or maximum:
            params["year"] = str(minimum) if minimum == maximum else f"{minimum or ''}-{maximum or ''}"
        data = fetch(S2_API + "/search", params, s2=True)
        rows, convert = data.get("data"), _semantic
        if rows is None and data.get("total") == 0:
            rows = []
    else:
        filters = ["has_abstract:true", "is_retracted:false"]
        if venue in OPENALEX_IDS:
            filters.append("primary_location.source.id:" + OPENALEX_IDS[venue])
        if minimum:
            filters.append(f"from_publication_date:{minimum}-01-01")
        if maximum:
            filters.append(f"to_publication_date:{maximum}-12-31")
        params = dict(search=topic, filter=",".join(filters), per_page=count,
                      select="id,title,abstract_inverted_index,authorships,doi,primary_location,publication_year")
        rows, convert = fetch(OA_API, params).get("results"), _openalex
    if not isinstance(rows, list):
        raise SearchError("Catalogue result list missing")
    papers = []
    for row in rows:
        try:
            papers.append(convert(row))
        except (AttributeError, TypeError, ValueError, KeyError):
            continue
    return papers, len(rows) - len(papers)
