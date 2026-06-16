from __future__ import annotations

from pathlib import Path

from src.backend.config import settings
from src.backend.core.milvus_store import MilvusVectorStore
from src.backend.core.siliconflow_client import SiliconFlowClient
from src.backend.services.document_loader import chunk_document, iter_documents


async def ingest_documents(data_dir: Path | None = None, reset: bool = True) -> tuple[int, int]:
    source_dir = data_dir or settings.data_raw_dir
    client = SiliconFlowClient()
    store = MilvusVectorStore()
    if reset:
        store.reset_collection()
    first_collection_write = True

    document_count = 0
    chunk_count = 0
    for title, path, text in iter_documents(source_dir):
        chunks = chunk_document(text)
        if not chunks:
            continue
        embeddings = await client.embeddings(chunks)
        relative_path = str(path.relative_to(settings.data_raw_dir.parent)) if path.is_relative_to(settings.data_raw_dir.parent) else str(path)
        if first_collection_write:
            store.ensure_collection(dimension=len(embeddings[0]))
            first_collection_write = False
        added = store.add_document(title=title, path=relative_path, chunks=chunks, embeddings=embeddings)
        document_count += 1
        chunk_count += added

    return document_count, chunk_count
