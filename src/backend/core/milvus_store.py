from __future__ import annotations

import uuid
from pathlib import Path

from pymilvus import DataType, MilvusClient

from src.backend.config import settings
from src.backend.schemas import Source


class MilvusStoreError(RuntimeError):
    pass


class MilvusVectorStore:
    def __init__(self) -> None:
        if not settings.milvus_ready:
            raise MilvusStoreError("MILVUS_URI, MILVUS_DATABASE or MILVUS_COLLECTION is not configured.")
        kwargs = {"uri": settings.milvus_uri}
        if settings.milvus_token:
            kwargs["token"] = settings.milvus_token
        admin_client = MilvusClient(**kwargs)
        if settings.milvus_database not in admin_client.list_databases():
            admin_client.create_database(settings.milvus_database)
        self.client = MilvusClient(**kwargs, db_name=settings.milvus_database)
        self.database_name = settings.milvus_database
        self.collection_name = settings.milvus_collection

    def collection_exists(self) -> bool:
        return self.client.has_collection(self.collection_name)

    def reset_collection(self) -> None:
        if self.collection_exists():
            self.client.drop_collection(self.collection_name)

    def ensure_collection(self, dimension: int, reset: bool = False) -> None:
        if reset and self.collection_exists():
            self.client.drop_collection(self.collection_name)
        if self.collection_exists():
            return

        schema = MilvusClient.create_schema(auto_id=False, enable_dynamic_field=False)
        schema.add_field("id", DataType.VARCHAR, is_primary=True, max_length=64)
        schema.add_field("document_id", DataType.VARCHAR, max_length=64)
        schema.add_field("title", DataType.VARCHAR, max_length=512)
        schema.add_field("path", DataType.VARCHAR, max_length=1024)
        schema.add_field("chunk_index", DataType.INT64)
        schema.add_field("text", DataType.VARCHAR, max_length=8192)
        schema.add_field("embedding", DataType.FLOAT_VECTOR, dim=dimension)

        index_params = self.client.prepare_index_params()
        index_params.add_index(
            field_name="embedding",
            index_type="AUTOINDEX",
            metric_type="COSINE",
        )
        self.client.create_collection(
            collection_name=self.collection_name,
            schema=schema,
            index_params=index_params,
        )

    def add_document(self, title: str, path: str | Path, chunks: list[str], embeddings: list[list[float]]) -> int:
        if not chunks:
            return 0
        dimension = len(embeddings[0])
        self.ensure_collection(dimension=dimension)
        document_id = str(uuid.uuid5(uuid.NAMESPACE_URL, str(path)))
        rows = []
        for index, (text, embedding) in enumerate(zip(chunks, embeddings)):
            rows.append(
                {
                    "id": str(uuid.uuid4()),
                    "document_id": document_id,
                    "title": title[:512],
                    "path": str(path)[:1024],
                    "chunk_index": index,
                    "text": text[:8192],
                    "embedding": embedding,
                }
            )
        if rows:
            self.client.insert(collection_name=self.collection_name, data=rows)
        return len(rows)

    def search(self, query_embedding: list[float], top_k: int) -> list[Source]:
        if not self.collection_exists():
            return []
        results = self.client.search(
            collection_name=self.collection_name,
            data=[query_embedding],
            anns_field="embedding",
            limit=top_k,
            output_fields=["document_id", "title", "path", "chunk_index", "text"],
            search_params={"metric_type": "COSINE", "params": {}},
        )
        sources: list[Source] = []
        for hit in results[0] if results else []:
            entity = hit.get("entity", {})
            sources.append(
                Source(
                    id=str(hit.get("id", "")),
                    document_id=str(entity.get("document_id", "")),
                    title=str(entity.get("title", "")),
                    path=str(entity.get("path", "")),
                    chunk_index=int(entity.get("chunk_index", 0)),
                    score=round(float(hit.get("distance", 0.0)), 4),
                    text=str(entity.get("text", "")),
                )
            )
        return sources

    def list_collections(self) -> list[str]:
        return self.client.list_collections()

    def list_databases(self) -> list[str]:
        kwargs = {"uri": settings.milvus_uri}
        if settings.milvus_token:
            kwargs["token"] = settings.milvus_token
        return MilvusClient(**kwargs).list_databases()
