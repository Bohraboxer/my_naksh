"""Configuration and env (no behavior change)."""
import logging
import os

# Paths: project root is parent of app/
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
DEFAULT_COLLECTION_NAME = os.getenv("DEFAULT_COLLECTION_NAME", "my_naksh")
DATA_DIR = os.getenv("DATA_DIR", os.path.join(_PROJECT_ROOT, "data"))

# Fallback docs when data/ is empty (used by seed and create collection)
DEFAULT_FALLBACK_DOCS = [
    "My Naksh is an astrology and birth chart service.",
    "Birth chart (kundli) uses date, place, and time of birth.",
]

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

SEED_ON_STARTUP = os.getenv("SEED_ON_STARTUP", "1").strip().lower() in ("1", "true", "yes")
# If True, delete existing default collection before seeding; if False, add docs to existing (no delete)
SEED_REPLACE_EXISTING = os.getenv("SEED_REPLACE_EXISTING", "1").strip().lower() in ("1", "true", "yes")

# Optional: max similarity score (Chroma L2 distance) allowed; only chunks with score <= this are returned. Unset = no threshold.
_sim = os.getenv("SIMILARITY_SCORE_THRESHOLD", "").strip()
SIMILARITY_SCORE_THRESHOLD: float | None = float(_sim) if _sim else None

LOG_LEVEL = getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO)
