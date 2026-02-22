"""In-memory session store (same as before)."""
from app.logger import logger

sessions = {}


def get_or_create_session(session_id: str) -> dict:
    if session_id in sessions:
        logger.debug("Session exists: %s (%s messages)", session_id[:8], len(sessions[session_id].get("messages", [])))
        return sessions[session_id]
    logger.info("New session: %s", session_id[:8] if len(session_id) > 8 else session_id)
    sessions[session_id] = {"messages": []}
    return sessions[session_id]
