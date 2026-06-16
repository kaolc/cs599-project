from __future__ import annotations

import re
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from src.backend.config import settings
from src.backend.core.milvus_store import MilvusVectorStore
from src.backend.core.neo4j_client import Neo4jKnowledgeGraph
from src.backend.core.siliconflow_client import SiliconFlowError
from src.backend.schemas import (
    ChatRequest,
    ChatResponse,
    ConversationDetail,
    ConversationListResponse,
    ConversationSummary,
    HealthResponse,
    IngestRequest,
    IngestResponse,
    UploadResponse,
)
from src.backend.services.document_loader import SUPPORTED_SUFFIXES
from src.backend.services.ingest_service import ingest_documents
from src.backend.services.memory import ConversationMemory
from src.backend.services.rag_graph import MilitaryRagGraph


app = FastAPI(
    title="Military Agentic RAG API",
    description="CS599 方向一：军事领域 Agentic RAG 增强问答系统",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    milvus_connected = False
    milvus_collection_exists = False
    if settings.milvus_ready:
        try:
            milvus = MilvusVectorStore()
            milvus_connected = True
            milvus_collection_exists = milvus.collection_exists()
        except Exception:
            milvus_connected = False

    neo4j_connected = False
    if settings.neo4j_ready:
        try:
            kg = Neo4jKnowledgeGraph()
            neo4j_connected = kg.verify()
            kg.close()
        except Exception:
            neo4j_connected = False

    return HealthResponse(
        status="ok",
        api_ready=settings.api_ready,
        llm_ready=settings.llm_ready,
        embedding_ready=settings.embedding_ready,
        llm_provider="DeepSeek official API",
        llm_model=settings.llm_model,
        embedding_provider="SiliconFlow",
        embedding_model=settings.embedding_model,
        milvus_ready=settings.milvus_ready,
        milvus_connected=milvus_connected,
        milvus_database=settings.milvus_database,
        milvus_collection=settings.milvus_collection,
        milvus_collection_exists=milvus_collection_exists,
        neo4j_ready=settings.neo4j_ready,
        neo4j_connected=neo4j_connected,
        vector_store_exists=settings.vector_store_path.exists(),
    )


@app.get("/api/conversations", response_model=ConversationListResponse)
async def list_conversations() -> ConversationListResponse:
    memory = ConversationMemory()
    return ConversationListResponse(conversations=memory.list_conversations())


@app.post("/api/conversations", response_model=ConversationSummary)
async def create_conversation() -> ConversationSummary:
    memory = ConversationMemory()
    return ConversationSummary(**memory.create_conversation())


@app.get("/api/conversations/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(conversation_id: str) -> ConversationDetail:
    memory = ConversationMemory()
    conversation = memory.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="会话不存在")
    return ConversationDetail(**conversation)


@app.delete("/api/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str) -> dict[str, str]:
    memory = ConversationMemory()
    if not memory.delete_conversation(conversation_id):
        raise HTTPException(status_code=404, detail="会话不存在")
    return {"status": "deleted"}


@app.post("/api/upload", response_model=UploadResponse)
async def upload_knowledge_base(files: list[UploadFile] = File(...)) -> UploadResponse:
    settings.data_raw_dir.mkdir(parents=True, exist_ok=True)
    saved_files: list[str] = []
    skipped_files: list[str] = []

    for file in files:
        original_name = Path(file.filename or "uploaded_file").name
        suffix = Path(original_name).suffix.lower()
        if suffix not in SUPPORTED_SUFFIXES:
            skipped_files.append(original_name)
            continue

        safe_name = _safe_filename(original_name)
        target = _dedupe_path(settings.data_raw_dir / safe_name)
        content = await file.read()
        target.write_bytes(content)
        saved_files.append(str(target.relative_to(settings.data_raw_dir.parent)))

    if not saved_files and skipped_files:
        raise HTTPException(
            status_code=400,
            detail=f"没有可上传的支持格式文件。支持：{', '.join(sorted(SUPPORTED_SUFFIXES))}",
        )

    return UploadResponse(
        saved_files=saved_files,
        skipped_files=skipped_files,
        message=f"已上传 {len(saved_files)} 个文件，跳过 {len(skipped_files)} 个不支持文件。",
    )


@app.post("/api/ingest", response_model=IngestResponse)
async def ingest(request: IngestRequest) -> IngestResponse:
    data_dir = Path(request.data_dir) if request.data_dir else settings.data_raw_dir
    if not data_dir.is_absolute():
        data_dir = settings.data_raw_dir.parent.parent / data_dir
    try:
        documents, chunks = await ingest_documents(data_dir=data_dir, reset=request.reset)
    except SiliconFlowError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return IngestResponse(
        documents=documents,
        chunks=chunks,
        store_path=f"milvus://{settings.milvus_database}/{settings.milvus_collection}",
        message=f"已完成 Milvus 入库：{documents} 个文档，{chunks} 个文本块，database={settings.milvus_database}, collection={settings.milvus_collection}。",
    )


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    try:
        graph = MilitaryRagGraph()
        result = await graph.run(question=request.question, conversation_id=request.conversation_id)
    except SiliconFlowError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return ChatResponse(
        conversation_id=result["conversation_id"],
        answer=result.get("answer", ""),
        route=result.get("route", "answered"),
        rag_route=result.get("rag_route", "none"),
        rewritten_query=result.get("rewritten_query", request.question),
        sources=result.get("sources", []),
        kg_sources=result.get("kg_sources", []),
        trace=result.get("trace", []),
    )


def _safe_filename(filename: str) -> str:
    stem = Path(filename).stem.strip() or "uploaded_file"
    suffix = Path(filename).suffix.lower()
    safe_stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", stem)
    safe_stem = re.sub(r"\s+", " ", safe_stem).strip(" .")
    return f"{safe_stem[:160]}{suffix}"


def _dedupe_path(path: Path) -> Path:
    if not path.exists():
        return path
    stem = path.stem
    suffix = path.suffix
    for index in range(1, 1000):
        candidate = path.with_name(f"{stem}_{index}{suffix}")
        if not candidate.exists():
            return candidate
    raise HTTPException(status_code=500, detail="无法生成不重复的上传文件名。")
