"""Public API for task A. Only the standard library is required."""
from __future__ import annotations

import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from .links import fingerprint, verify_paper
from .providers import SearchError, candidates, clean
from .venues import matches_venue, normalize_venue

__all__ = ["search", "search_papers", "SearchError"]
SOURCES = ("auto", "semantic", "openalex", "demo")
_STOP = set("a an and are as at be by for from in is of on or that the to using with".split())


def _tokens(text):
    words = set(re.findall(r"[^\W_]+", text.casefold()))
    return words - _STOP or words


def _relevance(terms, paper):
    title = _tokens(paper["title"])
    body = _tokens(paper["abstract"])
    hits = terms & (title | body)
    # One shared word ("machine") cannot establish a two-word topic.
    if len(hits) * 2 <= len(terms):
        return 0
    return len(hits) + len(terms & title)


def _validate(topic, venue, limit, year_from, year_to, source, verify):
    if not isinstance(topic, str) or not _tokens(topic) or len(topic) > 300:
        raise ValueError("Enter a research topic of 1–300 characters, preferably in English.")
    if not isinstance(venue, str) or not clean(venue) or len(venue) > 200:
        raise ValueError("Specify a target venue, e.g. ACL, ICML, NeurIPS or CVPR.")
    if type(limit) is not int or not 1 <= limit <= 20:
        raise ValueError("limit must be an integer between 1 and 20.")
    for year in (year_from, year_to):
        if year is not None and (type(year) is not int or not 1900 <= year <= date.today().year + 1):
            raise ValueError("Year is outside the supported range.")
    if year_from and year_to and year_from > year_to:
        raise ValueError("year_from must not exceed year_to.")
    if source not in SOURCES or (verify is not None and type(verify) is not bool):
        raise ValueError("Invalid source or verification option.")


def search(topic: str, venue: str, limit: int = 5, *, year_from: int | None = None,
           year_to: int | None = None, source: str = "auto", verify: bool | None = None) -> dict:
    """Return JSON-ready papers and diagnostics. Live searches verify URLs by default.

    'auto' requests Semantic Scholar first, then OpenAlex if needed. 'demo' only
    searches the packaged ACL example unless verify=True explicitly requests checks.
    Empty matches return []; a complete provider outage raises SearchError.
    """
    _validate(topic, venue, limit, year_from, year_to, source, verify)
    topic, venue_label = clean(topic), clean(venue)
    venue = normalize_venue(venue_label)
    editions = set(map(int, re.findall(r"(?<!\d)((?:19|20)\d\d)(?!\d)", venue_label)))
    if editions:
        if len(editions) != 1:
            raise ValueError("Use year_from and year_to for a range of conference years.")
        edition = editions.pop()
        if (year_from and edition < year_from) or (year_to and edition > year_to):
            raise ValueError("Conference year conflicts with the requested date range.")
        year_from = year_to = edition
    elif re.search(r"(?:acl|icml|neurips|nips|cvpr)\s*['’ -]?\d{2}$", venue_label, re.I):
        raise ValueError("Specify the conference year with four digits, e.g. ACL 2024.")
    verify = (source != "demo") if verify is None else verify
    query = dict(topic=topic, venue=venue, limit=limit, year_from=year_from,
                 year_to=year_to, source=source, verify=verify)
    providers = ("semantic", "openalex") if source == "auto" else (source,)
    papers, warnings, responded = [], [], []
    rejected = Counter()
    seen = set()
    terms = _tokens(topic)
    if source == "demo":
        warnings.append("Demo only: six ACL 2023 machine translation papers. No live search.")
    if not verify:
        warnings.append("Links were not checked during this run.")

    for provider in providers:
        if len(papers) >= limit:
            break
        try:
            rows, malformed = candidates(provider, topic, venue, year_from, year_to,
                                         min(100, max(20, 5 * limit)))
        except SearchError as exc:
            warnings.append(f"{provider}: {exc}")
            continue
        responded.append(provider)
        rejected["malformed"] += malformed
        ranked = []
        for row in rows:
            year = row.get("year")
            if (not row.get("title") or not row.get("abstract") or not row.get("url")
                    or type(year) is not int or not fingerprint(row["title"])):
                rejected["incomplete"] += 1
            elif not matches_venue(venue, row["venue_raw"]):
                rejected["venue"] += 1
            elif (year_from and year < year_from) or (year_to and year > year_to):
                rejected["year"] += 1
            else:
                score = _relevance(terms, row)
                if score:
                    ranked.append((score, row))
                else:
                    rejected["topic"] += 1

        # Preserve catalogue order for ties. Bound retries when hosts are unavailable.
        ranked.sort(key=lambda item: -item[0])
        pending = []
        queued = set()
        for _, row in ranked:
            keys = {"title:" + fingerprint(row["title"])}
            if row["doi"]:
                keys.add("doi:" + row["doi"].casefold())
            if keys & (seen | queued):
                rejected["duplicate"] += 1
                continue
            queued.update(keys)
            publication = row["url"]
            if row["source"] != "ACL Anthology" and publication == row["record_url"]:
                publication = None
            pending.append((keys, dict(row, publication_url=publication,
                                        link_status="unchecked", checked_at=None)))
        budget = min(len(pending), 2 * (limit - len(papers)) + 2)
        start = 0
        while start < budget and len(papers) < limit:
            batch = pending[start:start + min(4, limit - len(papers), budget - start)]
            start += len(batch)
            rows = [item[1] for item in batch]
            if verify:
                with ThreadPoolExecutor(max_workers=4) as pool:
                    rows = list(pool.map(verify_paper, rows))
            for (keys, _), paper in zip(batch, rows):
                if paper is None:
                    rejected["unverified"] += 1
                    continue
                seen.update(keys)
                papers.append(dict(id=f"P{len(papers)+1}", **paper))

    if not responded:
        raise SearchError("No catalogue available. " + " | ".join(warnings))
    if any(p["link_status"] == "verified_catalogue" for p in papers):
        warnings.append("Some links open catalogue metadata only. See link_status and publication_url.")
    if len(papers) < limit:
        warnings.append(f"Returned {len(papers)} of {limit}. Check filters, keywords and rejected counts.")
    return dict(query=query, papers=papers, providers=responded, rejected=dict(+rejected), warnings=warnings)


def search_papers(topic: str, venue: str, limit: int = 5, **options) -> list[dict]:
    """Convenience adapter for B. Use search() for warnings and filter statistics."""
    return search(topic, venue, limit, **options)["papers"]
