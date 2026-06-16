from __future__ import annotations

import json
from typing import Any, Literal, TypedDict

from src.backend.config import settings
from src.backend.core.kg_schema import ENTITY_TYPES, RELATION_TYPES, infer_schema_filters
from src.backend.core.milvus_store import MilvusStoreError, MilvusVectorStore
from src.backend.core.neo4j_client import Neo4jKnowledgeGraph, fallback_entity_terms
from src.backend.core.siliconflow_client import SiliconFlowClient
from src.backend.schemas import GraphSource, Source
from src.backend.services.memory import ConversationMemory
from src.backend.services.safety import is_high_risk_question, refusal_message

try:
    from langgraph.graph import END, StateGraph
except Exception:  # pragma: no cover
    END = None
    StateGraph = None


RagRoute = Literal["vector", "kg", "hybrid", "none"]


class RagState(TypedDict, total=False):
    question: str
    conversation_id: str
    history: list[dict[str, str]]
    route: str
    rag_route: RagRoute
    rewritten_query: str
    entities: list[str]
    query_embedding: list[float]
    sources: list[Source]
    kg_sources: list[GraphSource]
    schema_relations: list[str]
    schema_entity_types: list[str]
    answer: str
    trace: list[str]


class MilitaryRagGraph:
    def __init__(self) -> None:
        self.client = SiliconFlowClient()
        self.memory = ConversationMemory()
        self.graph = self._build_graph() if StateGraph else None

    async def run(self, question: str, conversation_id: str | None) -> RagState:
        cid = self.memory.ensure_conversation(conversation_id)
        state: RagState = {
            "question": question,
            "conversation_id": cid,
            "history": self.memory.history(cid),
            "rag_route": "none",
            "sources": [],
            "kg_sources": [],
            "trace": [],
        }
        result = await self.graph.ainvoke(state) if self.graph else await self._run_fallback(state)
        self.memory.append(cid, "user", question)
        self.memory.append(
            cid,
            "assistant",
            result.get("answer", ""),
            {
                "route": result.get("route", "answered"),
                "rag_route": result.get("rag_route", "none"),
                "rewritten_query": result.get("rewritten_query", question),
                "sources": [self._dump_model(source) for source in result.get("sources", [])],
                "kg_sources": [self._dump_model(source) for source in result.get("kg_sources", [])],
                "trace": result.get("trace", []),
            },
        )
        return result

    def _build_graph(self) -> Any:
        graph = StateGraph(RagState)
        graph.add_node("safety_guard", self._safety_guard)
        graph.add_node("rewrite_query", self._rewrite_query)
        graph.add_node("route_rag", self._route_rag)
        graph.add_node("vector_retrieve", self._vector_retrieve)
        graph.add_node("kg_retrieve", self._kg_retrieve)
        graph.add_node("hybrid_retrieve", self._hybrid_retrieve)
        graph.add_node("fuse_evidence", self._fuse_evidence)
        graph.add_node("generate_answer", self._answer)
        graph.add_node("verify", self._verify)

        graph.set_entry_point("safety_guard")
        graph.add_conditional_edges(
            "safety_guard",
            lambda state: "refused" if state.get("route") == "refused" else "continue",
            {"refused": END, "continue": "rewrite_query"},
        )
        graph.add_edge("rewrite_query", "route_rag")
        graph.add_conditional_edges(
            "route_rag",
            lambda state: state.get("rag_route", "vector"),
            {"vector": "vector_retrieve", "kg": "kg_retrieve", "hybrid": "hybrid_retrieve", "none": END},
        )
        graph.add_edge("vector_retrieve", "fuse_evidence")
        graph.add_edge("kg_retrieve", "fuse_evidence")
        graph.add_edge("hybrid_retrieve", "fuse_evidence")
        graph.add_conditional_edges(
            "fuse_evidence",
            lambda state: "generate_answer" if state.get("sources") or state.get("kg_sources") else "insufficient",
            {"generate_answer": "generate_answer", "insufficient": END},
        )
        graph.add_edge("generate_answer", "verify")
        graph.add_edge("verify", END)
        return graph.compile()

    async def _run_fallback(self, state: RagState) -> RagState:
        state = await self._safety_guard(state)
        if state.get("route") == "refused":
            return state
        state = await self._rewrite_query(state)
        state = await self._route_rag(state)
        if state.get("rag_route") == "kg":
            state = await self._kg_retrieve(state)
        elif state.get("rag_route") == "hybrid":
            state = await self._hybrid_retrieve(state)
        else:
            state = await self._vector_retrieve(state)
        state = await self._fuse_evidence(state)
        if not state.get("sources") and not state.get("kg_sources"):
            return state
        state = await self._answer(state)
        return await self._verify(state)

    async def _safety_guard(self, state: RagState) -> RagState:
        state["trace"].append("safety_guard")
        if is_high_risk_question(state["question"]):
            state["route"] = "refused"
            state["rag_route"] = "none"
            state["rewritten_query"] = state["question"]
            state["answer"] = refusal_message()
        return state

    async def _rewrite_query(self, state: RagState) -> RagState:
        state["trace"].append("rewrite_query")
        history_text = "\n".join(f"{item['role']}: {item['content']}" for item in state.get("history", [])[-4:])
        messages = [
            {
                "role": "system",
                "content": (
                    "你是军事公开知识库问答系统的查询改写器。"
                    "请把用户问题改写成适合检索的一句话查询，保留关键实体、时间、装备、组织和概念。"
                    "只输出改写后的查询，不要解释。"
                ),
            },
            {"role": "user", "content": f"历史对话：\n{history_text}\n\n当前问题：{state['question']}"},
        ]
        try:
            rewritten = await self.client.chat(messages, temperature=0.0)
        except Exception:
            rewritten = state["question"]
        state["rewritten_query"] = rewritten.strip() or state["question"]
        return state

    async def _route_rag(self, state: RagState) -> RagState:
        state["trace"].append("route_rag")
        question = state["question"]
        rewritten = state.get("rewritten_query", question)
        rule_route = self._rule_route(question + " " + rewritten)
        messages = [
            {
                "role": "system",
                "content": (
                    "你是 RAG 路由器，只能输出 vector、kg 或 hybrid。"
                    "vector 适合定义、概括、文档依据、长文本总结。"
                    "kg 适合实体关系、组织结构、装备归属、路径、多跳关系。"
                    "hybrid 适合既要文档解释又要结构化关系的问题。只输出一个单词。"
                ),
            },
            {"role": "user", "content": rewritten},
        ]
        try:
            model_route = (await self.client.chat(messages, temperature=0.0)).strip().lower()
        except Exception:
            model_route = rule_route
        if model_route not in {"vector", "kg", "hybrid"}:
            model_route = rule_route
        state["rag_route"] = model_route  # type: ignore[typeddict-item]
        return state

    async def _vector_retrieve(self, state: RagState) -> RagState:
        state["trace"].append("vector_retrieve")
        try:
            embedding = (await self.client.embeddings([state.get("rewritten_query", state["question"])]))[0]
            store = MilvusVectorStore()
            state["query_embedding"] = embedding
            state["sources"] = store.search(embedding, settings.top_k)
        except Exception as exc:
            state["sources"] = []
            state["trace"].append(f"vector_error:{type(exc).__name__}")
        return state

    async def _kg_retrieve(self, state: RagState) -> RagState:
        state["trace"].append("kg_retrieve")
        terms = await self._extract_entities(state)
        schema_relations, schema_entity_types = infer_schema_filters(
            f"{state.get('rewritten_query', '')} {state['question']}"
        )
        state["entities"] = terms
        state["schema_relations"] = schema_relations
        state["schema_entity_types"] = schema_entity_types
        if not terms:
            state["kg_sources"] = []
            return state
        try:
            kg = Neo4jKnowledgeGraph()
            state["kg_sources"] = kg.search_paths(
                terms=terms,
                limit=settings.kg_top_k,
                relation_types=schema_relations,
                entity_types=schema_entity_types,
            )
            kg.close()
        except Exception as exc:
            state["kg_sources"] = []
            state["trace"].append(f"kg_error:{type(exc).__name__}")
        return state

    async def _hybrid_retrieve(self, state: RagState) -> RagState:
        state["trace"].append("hybrid_retrieve")
        state = await self._vector_retrieve(state)
        state = await self._kg_retrieve(state)
        return state

    async def _fuse_evidence(self, state: RagState) -> RagState:
        state["trace"].append("fuse_evidence")
        sources = state.get("sources", [])
        kg_sources = state.get("kg_sources", [])
        state["sources"] = sorted(sources, key=lambda item: item.score, reverse=True)[: settings.top_k]
        state["kg_sources"] = sorted(kg_sources, key=lambda item: item.score, reverse=True)[: settings.kg_top_k]
        if not state["sources"] and not state["kg_sources"]:
            state["route"] = "insufficient_evidence"
            state["answer"] = "知识库和知识图谱中都没有检索到足够相关的依据，因此无法可靠回答该问题。"
        return state

    async def _answer(self, state: RagState) -> RagState:
        state["trace"].append("answer")
        context = self._format_context(state.get("sources", []), state.get("kg_sources", []))
        history_text = "\n".join(f"{item['role']}: {item['content']}" for item in state.get("history", [])[-6:])
        messages = [
            {
                "role": "system",
                "content": (
                    "你是军事公开资料问答助手。必须只依据给定的文档证据和图谱证据回答，不能编造。"
                    "文档证据使用 [D1]、[D2] 引用，图谱证据使用 [KG1]、[KG2] 引用。"
                    "如果证据不足，请明确说明无法确认。不要提供现实攻击、武器制造或规避安全防护的操作步骤。"
                ),
            },
            {
                "role": "user",
                "content": (
                    f"RAG 路由：{state.get('rag_route', 'none')}\n"
                    f"历史对话：\n{history_text}\n\n"
                    f"用户问题：{state['question']}\n\n"
                    f"证据：\n{context}\n\n"
                    "请生成中文回答。"
                ),
            },
        ]
        state["answer"] = await self.client.chat(messages, temperature=0.2)
        state["route"] = "answered"
        return state

    async def _verify(self, state: RagState) -> RagState:
        state["trace"].append("verify")
        answer = state.get("answer", "")
        has_vector = bool(state.get("sources"))
        has_kg = bool(state.get("kg_sources"))
        vector_cited = not has_vector or "[D" in answer
        kg_cited = not has_kg or "[KG" in answer
        if not vector_cited or not kg_cited:
            state["answer"] = (
                f"{answer}\n\n"
                "注：本回答由下方文档证据和/或图谱证据生成，模型未稳定输出全部引用标记时，请以来源列表为准。"
            )
        return state

    async def _extract_entities(self, state: RagState) -> list[str]:
        text = state.get("rewritten_query") or state["question"]
        messages = [
            {
                "role": "system",
                "content": (
                    "你是军事知识图谱实体抽取器。"
                    "从问题中抽取适合在 Neo4j 中检索的实体名，包括装备、组织、设施、国家、地点、事件、概念。"
                    f"图谱实体类型包括：{', '.join(ENTITY_TYPES)}。"
                    f"图谱关系类型包括：{', '.join(RELATION_TYPES)}。"
                    "只输出 JSON 数组，例如 [\"雷达\", \"某组织\"]。"
                ),
            },
            {"role": "user", "content": text},
        ]
        try:
            raw = await self.client.chat(messages, temperature=0.0)
            cleaned = raw.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.strip("`").removeprefix("json").strip()
            parsed = json.loads(cleaned)
            if isinstance(parsed, list):
                terms = [str(item).strip() for item in parsed if str(item).strip()]
                if terms:
                    return terms[:8]
        except Exception:
            pass
        return fallback_entity_terms(text)

    @staticmethod
    def _rule_route(text: str) -> RagRoute:
        kg_words = ["关系", "关联", "属于", "隶属", "路径", "实体", "连接", "组织", "设施", "装备", "节点", "图谱", "谁和谁"]
        vector_words = ["解释", "概括", "总结", "定义", "特征", "依据", "资料", "文档", "背景", "介绍"]
        kg_hit = any(word in text for word in kg_words)
        vector_hit = any(word in text for word in vector_words)
        if kg_hit and vector_hit:
            return "hybrid"
        if kg_hit:
            return "kg"
        return "vector"

    def _format_context(self, sources: list[Source], kg_sources: list[GraphSource]) -> str:
        parts: list[str] = []
        used = 0
        for index, source in enumerate(sources, start=1):
            remaining = settings.max_context_chars - used
            if remaining <= 0:
                break
            text = source.text.strip()[:remaining]
            used += len(text)
            parts.append(f"[D{index}] 标题：{source.title}\n路径：{source.path}\n片段：{text}")
        for index, source in enumerate(kg_sources, start=1):
            parts.append(
                f"[KG{index}] {source.title}\n"
                f"实体：{', '.join(source.entities)}\n"
                f"关系：{', '.join(source.relations)}\n"
                f"路径：{source.text}"
            )
        return "\n\n".join(parts)

    @staticmethod
    def _dump_model(item: Any) -> dict[str, Any]:
        if hasattr(item, "model_dump"):
            return item.model_dump()
        if hasattr(item, "dict"):
            return item.dict()
        return dict(item)
