"""Infer metadata filter (by source) from search query so we filter first, then similarity search within that set."""
import re

# Keywords (lowercase) -> source filename(s) to include. Enables "career + Aries" -> career_guidance + zodiac_traits.
KEYWORD_TO_SOURCES: dict[str, list[str]] = {
    # Life-area guidance (.txt)
    "career": ["career_guidance.txt"],
    "love": ["love_guidance.txt"],
    "spiritual": ["spiritual_guidance.txt"],
    "general": ["general.txt"],
    # Zodiac (one JSON, many keys)
    "aries": ["zodiac_traits.json"],
    "taurus": ["zodiac_traits.json"],
    "gemini": ["zodiac_traits.json"],
    "cancer": ["zodiac_traits.json"],
    "leo": ["zodiac_traits.json"],
    "virgo": ["zodiac_traits.json"],
    "libra": ["zodiac_traits.json"],
    "scorpio": ["zodiac_traits.json"],
    "sagittarius": ["zodiac_traits.json"],
    "capricorn": ["zodiac_traits.json"],
    "aquarius": ["zodiac_traits.json"],
    "pisces": ["zodiac_traits.json"],
    "zodiac": ["zodiac_traits.json"],
    "sign": ["zodiac_traits.json"],
    # Planets
    "sun": ["planetary_impacts.json"],
    "moon": ["planetary_impacts.json"],
    "mars": ["planetary_impacts.json"],
    "venus": ["planetary_impacts.json"],
    "mercury": ["planetary_impacts.json"],
    "jupiter": ["planetary_impacts.json"],
    "saturn": ["planetary_impacts.json"],
    "planet": ["planetary_impacts.json"],
    "planetary": ["planetary_impacts.json"],
    # Nakshatras
    "nakshatra": ["nakshatra_mapping.json"],
    "nakshatras": ["nakshatra_mapping.json"],
    "ashwini": ["nakshatra_mapping.json"],
    "bharani": ["nakshatra_mapping.json"],
    "krittika": ["nakshatra_mapping.json"],
    "rohini": ["nakshatra_mapping.json"],
    "mrigashira": ["nakshatra_mapping.json"],
    "ardra": ["nakshatra_mapping.json"],
    "punarvasu": ["nakshatra_mapping.json"],
    "pushya": ["nakshatra_mapping.json"],
    "ashlesha": ["nakshatra_mapping.json"],
    "magha": ["nakshatra_mapping.json"],
    "purva phalguni": ["nakshatra_mapping.json"],
    "uttara phalguni": ["nakshatra_mapping.json"],
}


def _tokenize_query(query: str) -> set[str]:
    """Lowercase and split into words; also keep 2-word phrases we care about (e.g. purva phalguni)."""
    q = (query or "").lower().strip()
    # Extract words (letters only, for matching)
    words = set(re.findall(r"[a-z]+", q))
    # Add 2-word nakshatra names if present
    if "purva" in words and "phalguni" in words:
        words.add("purva phalguni")
    if "uttara" in words and "phalguni" in words:
        words.add("uttara phalguni")
    return words


def infer_sources_from_query(query: str) -> set[str]:
    """Return set of source filenames to filter by (e.g. career_guidance.txt, zodiac_traits.json)."""
    words = _tokenize_query(query)
    sources: set[str] = set()
    for w in words:
        if w in KEYWORD_TO_SOURCES:
            sources.update(KEYWORD_TO_SOURCES[w])
    return sources


def build_metadata_filter(query: str) -> dict | None:
    """
    Build Chroma where filter: restrict to chunks whose metadata.source is in the inferred set.
    Returns None if no keywords matched (then no metadata filter; search over all chunks).
    """
    sources = infer_sources_from_query(query)
    if not sources:
        return None
    # Chroma: $or list of conditions
    return {"$or": [{"source": s} for s in sorted(sources)]}
