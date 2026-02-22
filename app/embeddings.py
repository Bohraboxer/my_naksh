"""OpenAI embeddings (same as before)."""
import os

from langchain_openai import OpenAIEmbeddings

from app.config import EMBEDDING_MODEL
from app.logger import logger

_embeddings = None


def get_embeddings():
    global _embeddings
    if _embeddings is None:
        logger.info("Using OpenAI embeddings (model=%s)", EMBEDDING_MODEL)
        _embeddings = OpenAIEmbeddings(model=EMBEDDING_MODEL, api_key=os.getenv("OPENAI_API_KEY"))
    return _embeddings
