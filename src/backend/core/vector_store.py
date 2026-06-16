from __future__ import annotations

import json
import math
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path

from src.backend.core.text_splitter import tokenize_for_keyword
from src.backend.schemas import Source


@dataclass
class ChunkRecord:
    id: str
    document_id: str
    title: str
    path: str
    chunk_index: int
    text: str
    embedding: list[float]


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if not left_norm or not right_norm:
        return 0.0
    return dot / (left_norm * right_norm)


class LocalVectorStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.records: list[ChunkRecord] = []
        self.load()

    def load(self) -> None:
        if not self.path.exists():
            self.records = []
            return
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.records = [ChunkRecord(**item) for item in data.get("chunks", [])]

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"version": 1, "chunks": [asdict(record) for record in self.records]}
        self.path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def reset(self) -> None:
        self.records = []
        self.save()

    def add_document(self, title: str, path: str, chunks: list[str], embeddings: list[list[float]]) -> int:
        document_id = str(uuid.uuid5(uuid.NAMESPACE_URL, path))
        for index, (text, embedding) in enumerate(zip(chunks, embeddings)):
            self.records.append(
                ChunkRecord(
                    id=str(uuid.uuid4()),
                    document_id=document_id,
                    title=title,
                    path=path,
                    chunk_index=index,
                    text=text,
                    embedding=embedding,
                )
            )
        return len(chunks)

    def search(self, query: str, query_embedding: list[float], top_k: int) -> list[Source]:
        query_tokens = tokenize_for_keyword(query)
        scored: list[tuple[float, ChunkRecord]] = []
        for record in self.records:
            vector_score = cosine_similarity(query_embedding, record.embedding)
            doc_tokens = tokenize_for_keyword(record.text + " " + record.title)
            lexical_score = len(query_tokens & doc_tokens) / max(len(query_tokens), 1)
            score = 0.78 * vector_score + 0.22 * lexical_score
            scored.append((score, record))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [
            Source(
                id=record.id,
                document_id=record.document_id,
                title=record.title,
                path=record.path,
                chunk_index=record.chunk_index,
                score=round(float(score), 4),
                text=record.text,
            )
            for score, record in scored[:top_k]
            if score > 0
        ]
