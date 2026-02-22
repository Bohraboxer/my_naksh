# My Naksh

MyNaksh chat API: FastAPI + ReAct agent using OpenAI LLM with RAG using ChromaDB vector Database. 
Knowledge base is loaded from `data/` and indexed in a default vector collection (my_naksh).
chat uses session history and a `vector_search` tool with metadata-first filtering.

---

## Quick start

pip install -r requirements.txt

#########
create a .env and add these api Keys

OPENAI_API_KEY=OPENAI_API_KEY
EMBEDDING_MODEL ="text-embedding-3-small"
SEED_ON_STARTUP=0
SEED_REPLACE_EXISTING=1
SIMILARITY_SCORE_THRESHOLD=1.5
##########


uvicorn main:app --reload



- API docs: http://127.0.0.1:8000/docs  
- Base URL: http://127.0.0.1:8000  

---

## cURL examples

```bash
# Chat (first message)
curl -X POST http://127.0.0.1:8000/chat -H "Content-Type: application/json" -d '{"message": "What is Aries personality?"}'

# Chat (follow-up: use session_id from previous response)
curl -X POST http://127.0.0.1:8000/chat -H "Content-Type: application/json" -d '{"message": "Tell me more", "session_id": "YOUR_SESSION_ID"}'

# List collections
curl http://127.0.0.1:8000/collections

# Seed default collection from data/
curl -X POST http://127.0.0.1:8000/collections/seed

# Create collection from data/ (no docs)
curl -X POST http://127.0.0.1:8000/collections -H "Content-Type: application/json" -d '{"name": "my_naksh", "replace": true}'
```

---

## Docker

```bash
docker build -t my-naksh .
docker run -p 8000:8000 --env-file .env my-naksh
```
