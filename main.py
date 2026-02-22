import uuid

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from langchain_core.messages import HumanMessage, AIMessage

from app.config import DEFAULT_COLLECTION_NAME, DEFAULT_FALLBACK_DOCS, SEED_REPLACE_EXISTING
from app.logger import logger
from app.schemas import CreateCollectionRequest, ChatRequest, ChatResponse
from app.session import get_or_create_session
from app.agent import get_agent
from app.vectorstore import list_collections, create_collection, ensure_default_collection
from app.knowledge import load_knowledge_from_data

app = FastAPI(title="My Naksh")

# Max chars of message content to log (rest truncated)
_CONVERSATION_LOG_CONTENT_MAX = 500


def logging_conversation_for_llm(messages: list, session_id: str) -> None:
    """Logging conversation that would be sent to the LLM."""
    logger.info("Logging conversation that would be sent to the LLM (session_id=%s, message_count=%s)", session_id[:8], len(messages))
    for i, m in enumerate(messages):
        if isinstance(m, HumanMessage):
            role = "human"
        elif isinstance(m, AIMessage):
            role = "assistant"
        else:
            role = type(m).__name__
        content = getattr(m, "content", None)
        if content is None:
            content_str = "(no content)"
        elif isinstance(content, str):
            content_str = content
        else:
            content_str = str(content)
        if len(content_str) > _CONVERSATION_LOG_CONTENT_MAX:
            content_str = content_str[:_CONVERSATION_LOG_CONTENT_MAX] + "..."
        logger.info("chat:   [%s] %s: %s", i + 1, role, content_str)

# runt this when the app starts
@app.on_event("startup")
def startup():
    """
    Run this when the app starts
    """
    logger.info("Running this when the app starts")
    try:
        ensure_default_collection()
    except Exception as e:
        logger.warning("Startup: default collection skipped: %s", e)
    logger.info("Startup complete")


@app.get("/collections")
def list_collections_api():
    """
    List all collections
    """
    names = list_collections()
    logger.info("GET /collections -> %s", names)
    return {"collections": names}


@app.post("/collections")
def create_collection_api(req: CreateCollectionRequest):
    """
    to create a new collection
    """
    if not req.documents:
        # loading the knowledge from the data/ directory
        docs = load_knowledge_from_data() 
        if not docs:
            # if no docs are available then use the default fallback info
            docs = DEFAULT_FALLBACK_DOCS
        logger.info("POST /collections: name=%s, using default data/ (%s docs), replace=%s", req.name, len(docs), req.replace)
        # create the collections from data/ directory
        return create_collection(req.name, docs, replace=req.replace)
    logger.info("POST /collections: name=%s, documents=%s, replace=%s", req.name, len(req.documents), req.replace)
    # create the collection from the documents provided by the user
    return create_collection(req.name, req.documents, replace=req.replace)


@app.post("/collections/seed")
def seed_default_collection():
    """
    To build the vector store from the data/ directory if present else use the default fallback data
    """
    # loading the knowledge from the data/ directory
    docs = load_knowledge_from_data()
    if not docs:
        # if no docs are available then use the default fallback info
        docs = DEFAULT_FALLBACK_DOCS
    # create the collection from the documents provided by the user OR THE DEFAULT FALLBACK INFO
    create_collection(DEFAULT_COLLECTION_NAME, docs, replace=SEED_REPLACE_EXISTING)
    return {"collection": DEFAULT_COLLECTION_NAME, "documents_added": len(docs)}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """
    To chat with the LLM
    """
    session_id = (request.session_id or "").strip() or str(uuid.uuid4())
    is_new = not (request.session_id or "").strip()
    if is_new:
        logger.info("POST /chat: new session_id=%s", session_id[:8])
    else:
        logger.debug("POST /chat: session_id=%s", session_id[:8])
    msg_preview = request.message[:60] + "..." if len(request.message) > 60 else request.message
    logger.info("Message (%s chars): %s", len(request.message), msg_preview)

    session = get_or_create_session(session_id)
    messages = list(session.get("messages", []))
    messages.append(HumanMessage(content=request.message))

    # Log the full conversation (messages) that will be sent to the LLM
    logging_conversation_for_llm(messages, session_id)
    
    # invoking the agent and adding messages to the session
    result = get_agent().invoke(
        {"messages": messages},
        config={"configurable": {"thread_id": session_id}},
    )
    # getting the messages from the result
    out_messages = result.get("messages", [])

    # getting the last message from the result as the reply
    last_content = ""
    for m in reversed(out_messages):
        if isinstance(m, AIMessage) and m.content:
            last_content = m.content if isinstance(m.content, str) else str(m.content)
            break

    session["messages"] = out_messages
    # returning the reply or a default message if no reply is generated
    reply = last_content or "I couldn't generate a reply."
    logger.info("Reply (%s chars), session_id=%s", len(reply), session_id[:8])
    return ChatResponse(reply=reply, session_id=session_id)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
