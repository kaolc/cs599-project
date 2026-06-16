from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Source(BaseModel):
    source_type: Literal["vector"] = "vector"
    id: str
    document_id: str
    title: str
    path: str
    chunk_index: int
    score: float
    text: str


class GraphSource(BaseModel):
    source_type: Literal["kg"] = "kg"
    id: str
    title: str
    text: str
    score: float
    entities: list[str] = []
    relations: list[str] = []


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    conversation_id: str | None = None


class ChatResponse(BaseModel):
    conversation_id: str
    answer: str
    route: Literal["answered", "refused", "insufficient_evidence"]
    rag_route: Literal["vector", "kg", "hybrid", "none"]
    rewritten_query: str
    sources: list[Source]
    kg_sources: list[GraphSource] = []
    trace: list[str]


class ConversationMessage(BaseModel):
    role: str
    content: str
    created_at: str | None = None
    route: str | None = None
    rag_route: str | None = None
    rewritten_query: str | None = None
    sources: list[Source] = Field(default_factory=list)
    kg_sources: list[GraphSource] = Field(default_factory=list)
    trace: list[str] = Field(default_factory=list)


class ConversationSummary(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int


class ConversationDetail(ConversationSummary):
    messages: list[ConversationMessage]


class ConversationListResponse(BaseModel):
    conversations: list[ConversationSummary]


class IngestRequest(BaseModel):
    data_dir: str | None = None
    reset: bool = True


class IngestResponse(BaseModel):
    documents: int
    chunks: int
    store_path: str
    message: str


class UploadResponse(BaseModel):
    saved_files: list[str]
    skipped_files: list[str] = []
    message: str


class HealthResponse(BaseModel):
    status: str
    api_ready: bool
    llm_ready: bool
    embedding_ready: bool
    llm_provider: str
    llm_model: str
    embedding_provider: str
    embedding_model: str
    milvus_ready: bool
    milvus_connected: bool
    milvus_database: str
    milvus_collection: str
    milvus_collection_exists: bool
    neo4j_ready: bool
    neo4j_connected: bool
    vector_store_exists: bool
