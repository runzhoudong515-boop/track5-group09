"""Conservative venue matching for publication metadata, never for abstracts."""

import re
import unicodedata


# Match the entire venue. A substring like "ACL" also occurs in "NAACL",
# "Findings of ACL", or workshop names, none of which is an ACL main paper.
_NAMES = {
    "ACL": r"acl|annual meeting of (?:the )?association for computational linguistics",
    "ICML": r"icml|international (?:conference|conf) on machine learning",
    "NeurIPS": (
        r"neurips|nips|(?:advances in |(?:annual )?conference on )?"
        r"neural information processing systems"
    ),
    "CVPR": (
        r"cvpr|(?:ieee (?:cvf )?)?(?:(?:international )?conference on )?"
        r"computer vision and pattern recognition"
    ),
}
_EDITION = (
    r"\d{1,4}(?:st|nd|rd|th)?|"
    r"(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety) "
    r"(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth)|"
    r"twentieth|thirtieth|fortieth|fiftieth|sixtieth|seventieth|eightieth|ninetieth"
)
_PREFIX = rf"(?:(?:proceedings of|proc of|proc|the|{_EDITION}) )*"
_VOLUME = r"(?: (?:vol(?:ume)? )?\d{1,4})*"


def _pattern(venue: str, names: str) -> re.Pattern:
    # Some indexes repeat the full conference name and acronym in either order.
    name = rf"(?:{names}){_VOLUME}"
    section = r"(?: (?:long|short) papers)?" if venue == "ACL" else ""
    return re.compile(rf"{_PREFIX}{name}(?: {name})?{section}")


_PATTERNS = {venue: _pattern(venue, names) for venue, names in _NAMES.items()}


def normalize_venue(value: str) -> str:
    """Return a known canonical venue, or preserve an unknown label for display."""
    label = " ".join(unicodedata.normalize("NFKC", value or "").split())
    words = re.sub(r"[\W_]+", " ", label.casefold()).strip()
    for venue, pattern in _PATTERNS.items():
        if pattern.fullmatch(words):
            return venue
    return label


def matches_venue(target: str, evidence: str) -> bool:
    """Empty target means no filter. Other targets require explicit metadata."""
    expected = normalize_venue(target)
    return not expected or expected.casefold() == normalize_venue(evidence).casefold()
