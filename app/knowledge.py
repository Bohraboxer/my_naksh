"""Load knowledge base from data/ folder.
For .json files: one point (one top-level key) = one chunk with metadata.
For .txt files: whole file = one chunk, metadata = filename (source).
"""
import json
import os

from app.config import DATA_DIR
from app.logger import logger

# Chunk = {"text": str, "metadata": dict} (e.g. source=filename for .txt; source, type, key for .json)
ChunkDict = dict


def _chunks_from_json(path, format_chunk, source: str, type_: str):
    """
    Load a JSON object file; one top-level key = one chunk with metadata.
    format_chunk(key, value) -> str or None (None skips).
    """
    if not os.path.isfile(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return []
        chunks: list[ChunkDict] = []
        for key, value in data.items():
            text = format_chunk(key, value)
            if text:
                chunks.append({
                    "text": text,
                    "metadata": {"source": source, "type": type_, "key": key},
                })
        return chunks
    except Exception as e:
        logger.warning("Could not load %s: %s", os.path.basename(path), e)
        return []


def _chunk_from_txt(path, filename: str) -> ChunkDict | None:
    """Read whole .txt file as one chunk; metadata = filename (source)."""
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read().strip()
        if not text:
            return None
        return {"text": text, "metadata": {"source": filename}}
    except Exception as e:
        logger.warning("Could not load %s: %s", filename, e)
        return None


def load_knowledge_from_data() -> list[ChunkDict]:
    """
    Load knowledge base from data/ folder.
    JSON: one point (one key) = one chunk with metadata (source, type, key).
    TXT: whole file = one chunk, metadata = filename (source).
    Returns list of {"text": str, "metadata": dict}.
    """
    chunks: list[ChunkDict] = []
    if not os.path.isdir(DATA_DIR):
        logger.debug("Data dir not found: %s", DATA_DIR)
        return chunks

    # .txt — whole file = one chunk, metadata = filename
    for filename in ["general.txt", "career_guidance.txt", "love_guidance.txt", "spiritual_guidance.txt"]:
        path = os.path.join(DATA_DIR, filename)
        one = _chunk_from_txt(path, filename)
        if one:
            chunks.append(one)

    # JSON: one point (one key) = one chunk with metadata
    path = os.path.join(DATA_DIR, "zodiac_traits.json")
    def _zodiac_chunk(sign, traits):
        if not isinstance(traits, dict):
            return None
        parts = [f"Zodiac {sign}: personality — {traits.get('personality', '')}"]
        if traits.get("strengths"):
            parts.append(f"Strengths: {traits['strengths']}")
        if traits.get("challenges"):
            parts.append(f"Challenges: {traits['challenges']}")
        return " ".join(parts)
    chunks.extend(_chunks_from_json(path, _zodiac_chunk, "zodiac_traits.json", "zodiac"))

    path = os.path.join(DATA_DIR, "planetary_impacts.json")
    def _planet_chunk(planet, impact):
        return f"Planet {planet}: {impact}" if isinstance(impact, str) else None
    chunks.extend(_chunks_from_json(path, _planet_chunk, "planetary_impacts.json", "planet"))

    path = os.path.join(DATA_DIR, "nakshatra_mapping.json")
    def _nakshatra_chunk(nakshatra, desc):
        return f"Nakshatra {nakshatra}: {desc}" if isinstance(desc, str) else None
    chunks.extend(_chunks_from_json(path, _nakshatra_chunk, "nakshatra_mapping.json", "nakshatra"))

    logger.info("Loaded %s chunks from data/ (with metadata)", len(chunks))
    return chunks
