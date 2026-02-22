"""Chroma vectorstore: get, create, list collections; seed default. Supports metadata per document."""
from fastapi import HTTPException
from langchain_chroma import Chroma

from app.embeddings import get_embeddings
from app.config import CHROMA_PERSIST_DIR, DEFAULT_COLLECTION_NAME, DEFAULT_FALLBACK_DOCS, SEED_ON_STARTUP, SEED_REPLACE_EXISTING
from app.knowledge import load_knowledge_from_data
from app.logger import logger

_vectorstore_cache = {}


def _normalize_documents(documents):
    """
    Accept list[str] or list[dict with "text" and optional "metadata"].
    Return (texts, metadatas) for Chroma. Metadatas use only str/int/float/bool values.
    """
    texts = []
    metadatas = []
    for doc in documents:
        if isinstance(doc, str):
            texts.append(doc)
            metadatas.append({})
        elif isinstance(doc, dict) and "text" in doc:
            texts.append(doc["text"])
            meta = doc.get("metadata") or {}
            # Chroma allows str, int, float, bool; skip None
            metadatas.append({k: v for k, v in meta.items() if v is not None})
        else:
            raise HTTPException(status_code=400, detail="Each document must be a string or dict with 'text' and optional 'metadata'.")
    return texts, metadatas


def get_vectorstore(collection_name: str):
    if collection_name in _vectorstore_cache:
        logger.debug("vectorstore cache hit: %s", collection_name)
        return _vectorstore_cache[collection_name]
    logger.debug("Creating vectorstore for collection: %s", collection_name)
    vs = Chroma(
        collection_name=collection_name,
        embedding_function=get_embeddings(),
        persist_directory=CHROMA_PERSIST_DIR,
    )
    _vectorstore_cache[collection_name] = vs
    return vs


def create_collection(name: str, documents: list, replace: bool = False) -> dict:
    """
    Create a Chroma collection. documents: list[str] or list[dict with "text", optional "metadata"].
    """
    if not documents:
        raise HTTPException(status_code=400, detail="documents list cannot be empty")
    if name in _vectorstore_cache:
        del _vectorstore_cache[name]
    try:
        texts, metadatas = _normalize_documents(documents)
        import chromadb
        client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
        if replace:
            try:
                client.delete_collection(name)
            except Exception:
                pass
        Chroma.from_texts(
            texts=texts,
            embedding=get_embeddings(),
            collection_name=name,
            persist_directory=CHROMA_PERSIST_DIR,
            metadatas=metadatas,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("create_collection failed: %s", name)
        raise HTTPException(status_code=500, detail=f"Chroma error: {e}")
    logger.info("Created collection %s with %s documents (replace=%s)", name, len(texts), replace)
    return {"collection": name, "documents_added": len(texts)}


def list_collections() -> list[str]:
    try:
        import chromadb
        client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
        return [c.name for c in client.list_collections()]
    except Exception:
        return []


def ensure_default_collection():
    try:
        names = list_collections()
        if not SEED_ON_STARTUP and DEFAULT_COLLECTION_NAME in names:
            logger.info("SEED_ON_STARTUP=0: skipping seed (collection exists). Use POST /collections/seed to refresh.")
            return
        docs = load_knowledge_from_data()
        if not docs:
            docs = DEFAULT_FALLBACK_DOCS
            logger.info("No data/ found; seeding default collection from fallback (%s docs)", len(docs))
        else:
            logger.info("Seeding default collection from data/ (%s chunks with metadata)", len(docs))
        create_collection(DEFAULT_COLLECTION_NAME, docs, replace=SEED_REPLACE_EXISTING)
    except Exception as e:
        logger.warning("Could not seed default collection (check OPENAI_API_KEY and retry POST /collections/seed later): %s", e)
