"""Request/response models (same as before)."""
from pydantic import BaseModel, Field


class CreateCollectionRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200, description="Collection name")
    documents: list[str] = Field(
        default_factory=list,
        description="Optional. Texts to embed and store. If omitted or empty, collection is seeded from the default data/ folder.",
    )
    replace: bool = Field(False, description="If True, delete existing collection with this name first")


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    session_id: str | None = Field(
        None,
        description="Postman: Leave empty for 1st message. Then copy 'session_id' from response into this field for follow-up messages so conversation continues.",
    )


class ChatResponse(BaseModel):
    reply: str
    session_id: str
