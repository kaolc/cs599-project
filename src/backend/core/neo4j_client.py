from __future__ import annotations

import re
import uuid
from typing import Any

from neo4j import GraphDatabase

from src.backend.config import settings
from src.backend.core.kg_schema import RELATION_TYPES
from src.backend.schemas import GraphSource


class Neo4jStoreError(RuntimeError):
    pass


class Neo4jKnowledgeGraph:
    def __init__(self) -> None:
        if not settings.neo4j_ready:
            raise Neo4jStoreError("Neo4j connection settings are not configured.")
        self.driver = GraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_username, settings.neo4j_password),
        )
        self.database = settings.neo4j_database

    def close(self) -> None:
        self.driver.close()

    def verify(self) -> bool:
        self.driver.verify_connectivity()
        with self.driver.session(database=self.database) as session:
            value = session.run("RETURN 1 AS ok").single()["ok"]
        return value == 1

    def labels(self, limit: int = 20) -> list[str]:
        with self.driver.session(database=self.database) as session:
            result = session.run("CALL db.labels() YIELD label RETURN collect(label)[0..$limit] AS labels", limit=limit)
            return list(result.single()["labels"])

    def search_paths(
        self,
        terms: list[str],
        limit: int,
        relation_types: list[str] | None = None,
        entity_types: list[str] | None = None,
    ) -> list[GraphSource]:
        clean_terms = [term.strip() for term in terms if term and term.strip()]
        if not clean_terms:
            return []
        relation_types = [item for item in relation_types or [] if item in RELATION_TYPES]
        entity_types = entity_types or []
        props = ["name", "title", "label", "id", "human_readable_id", "type", "description", "summary", "text", "raw_content"]
        query = """
        MATCH p=(n)-[*1..2]-(m)
        WHERE any(term IN $terms WHERE
            any(prop IN $props WHERE toLower(coalesce(toString(n[prop]), "")) CONTAINS toLower(term))
            OR any(prop IN $props WHERE toLower(coalesce(toString(m[prop]), "")) CONTAINS toLower(term))
        )
        AND (size($entity_types) = 0 OR size($relation_types) > 0 OR n.type IN $entity_types OR m.type IN $entity_types)
        AND (size($relation_types) = 0 OR any(rel IN relationships(p) WHERE rel.type IN $relation_types))
        RETURN p
        LIMIT $limit
        """
        with self.driver.session(database=self.database) as session:
            records = list(
                session.run(
                    query,
                    terms=clean_terms,
                    props=props,
                    relation_types=relation_types,
                    entity_types=entity_types,
                    limit=limit,
                )
            )
            if records:
                return [self._path_to_source(record["p"], index) for index, record in enumerate(records, start=1)]
            node_query = """
            MATCH (n)
            WHERE any(term IN $terms WHERE
                any(prop IN $props WHERE toLower(coalesce(toString(n[prop]), "")) CONTAINS toLower(term))
            )
            AND (size($entity_types) = 0 OR n.type IN $entity_types)
            RETURN n
            LIMIT $limit
            """
            node_records = list(session.run(node_query, terms=clean_terms, props=props, entity_types=entity_types, limit=limit))
        return [self._node_to_source(record["n"], index) for index, record in enumerate(node_records, start=1)]

    def _path_to_source(self, path: Any, index: int) -> GraphSource:
        entities: list[str] = []
        relations: list[str] = []
        segments: list[str] = []

        for node in path.nodes:
            name = self._node_name(node)
            if name not in entities:
                entities.append(name)

        for relationship in path.relationships:
            relation = relationship.get("type") or relationship.type
            relations.append(relation)

        for relationship in path.relationships:
            start = self._node_name(relationship.start_node)
            end = self._node_name(relationship.end_node)
            relation = relationship.get("type") or relationship.type
            segments.append(f"{start} -[{relation}]-> {end}")

        text = "；".join(segments) if segments else "；".join(entities)
        return GraphSource(
            id=str(uuid.uuid4()),
            title=f"Neo4j path {index}",
            text=text,
            score=max(0.1, 1.0 - (index - 1) * 0.05),
            entities=entities,
            relations=relations,
        )

    def _node_to_source(self, node: Any, index: int) -> GraphSource:
        name = self._node_name(node)
        data = dict(node)
        summary = (
            data.get("description")
            or data.get("summary")
            or data.get("text")
            or data.get("raw_content")
            or data.get("full_content")
            or ""
        )
        labels = list(node.labels)
        text = f"{name}（标签：{', '.join(labels) or 'Unknown'}）"
        if summary:
            text = f"{text}：{str(summary)[:600]}"
        return GraphSource(
            id=str(uuid.uuid4()),
            title=f"Neo4j entity {index}",
            text=text,
            score=max(0.1, 0.8 - (index - 1) * 0.05),
            entities=[name],
            relations=[],
        )

    @staticmethod
    def _node_name(node: Any) -> str:
        data = dict(node)
        for key in ("name", "title", "label", "id", "human_readable_id", "名称", "名称_cn"):
            value = data.get(key)
            if value:
                return str(value)
        labels = list(node.labels)
        return f"{labels[0] if labels else 'Node'}#{node.id}"


def fallback_entity_terms(text: str, limit: int = 8) -> list[str]:
    terms: list[str] = []
    quoted = re.findall(r"[“\"']([^“\"']{2,40})[”\"']", text)
    terms.extend(quoted)
    cjk_runs = re.findall(r"[\u4e00-\u9fffA-Za-z0-9·\-]{2,24}", text)
    stop_words = {
        "什么",
        "哪些",
        "请问",
        "说明",
        "解释",
        "概括",
        "关系",
        "关联",
        "属于",
        "涉及",
        "主要",
        "特征",
        "知识库",
    }
    for item in cjk_runs:
        if item in stop_words:
            continue
        if item not in terms:
            terms.append(item)
    return terms[:limit]
