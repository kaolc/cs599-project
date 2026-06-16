# API Spec

本文档描述军事知识库 Agentic RAG 系统的后端接口。所有接口默认服务地址为：

```text
http://localhost:8000
```

## GET `/api/health`

查看 API、Milvus、Neo4j、Milvus database 和 collection 状态。

### Response

```json
{
  "status": "ok",
  "api_ready": true,
  "llm_ready": true,
  "embedding_ready": true,
  "llm_provider": "DeepSeek official API",
  "llm_model": "deepseek-v4-flash",
  "embedding_provider": "SiliconFlow",
  "embedding_model": "BAAI/bge-m3",
  "milvus_ready": true,
  "milvus_connected": true,
  "milvus_database": "military_rag",
  "milvus_collection": "military_chunks",
  "milvus_collection_exists": true,
  "neo4j_ready": true,
  "neo4j_connected": true,
  "vector_store_exists": false
}
```

## POST `/api/upload`

上传知识库文件到 `data/raw`。支持 `.pdf`、`.txt`、`.md`、`.markdown`、`.csv`、`.json`、`.jsonl`。

### Request

`multipart/form-data`

```text
files: File[]
```

### Response

```json
{
  "saved_files": ["raw/Destroyers (DDG 51).pdf"],
  "skipped_files": [],
  "message": "已上传 1 个文件，跳过 0 个不支持文件。"
}
```

## POST `/api/ingest`

读取数据目录，抽取文本，切分 chunk，调用 SiliconFlow Embedding，并重建 Milvus 文档向量索引。

### Request

```json
{
  "data_dir": "data/raw",
  "reset": true
}
```

字段说明：

- `data_dir`: 可选。为空时默认读取 `.env` 中的 `DATA_RAW_DIR`。
- `reset`: 是否删除并重建 Milvus collection。

### Response

```json
{
  "documents": 174,
  "chunks": 912,
  "store_path": "milvus://military_rag/military_chunks",
  "message": "已完成 Milvus 入库：174 个文档，912 个文本块，database=military_rag, collection=military_chunks。"
}
```

## POST `/api/chat`

提交问题并获得 Agentic RAG 回答。系统会经过安全检查、查询改写、RAG 路由、向量检索、图谱检索、证据融合、答案生成和引用校验。

### Request

```json
{
  "question": "DDG 51 Destroyer 搭载了哪些武器系统和雷达？",
  "conversation_id": null
}
```

### Response

```json
{
  "conversation_id": "uuid",
  "answer": "根据文档证据和图谱证据，DDG 51 ... [D1][KG1]",
  "route": "answered",
  "rag_route": "hybrid",
  "rewritten_query": "DDG 51 Destroyer 武器系统 雷达",
  "sources": [
    {
      "source_type": "vector",
      "id": "chunk-id",
      "document_id": "doc-id",
      "title": "Destroyers (DDG 51)",
      "path": "data/raw/Destroyers (DDG 51).pdf",
      "chunk_index": 0,
      "score": 0.82,
      "text": "..."
    }
  ],
  "kg_sources": [
    {
      "source_type": "kg",
      "id": "kg-id",
      "title": "Neo4j path 1",
      "text": "Arleigh Burke class -[搭载武器]-> Mk 41 VLS",
      "score": 1.0,
      "entities": ["Arleigh Burke class", "Mk 41 VLS"],
      "relations": ["搭载武器"]
    }
  ],
  "trace": [
    "safety_guard",
    "rewrite_query",
    "route_rag",
    "hybrid_retrieve",
    "vector_retrieve",
    "kg_retrieve",
    "fuse_evidence",
    "answer",
    "verify"
  ]
}
```

### route 字段

- `answered`: 已生成回答。
- `refused`: 安全拒答。
- `insufficient_evidence`: 文档和图谱中均未检索到足够依据。

### rag_route 字段

- `vector`: 使用 Milvus 文档向量检索。
- `kg`: 使用 Neo4j 知识图谱检索。
- `hybrid`: 同时使用 Milvus 和 Neo4j。
- `none`: 安全拒答或无需检索。

## GET `/api/conversations`

获取历史对话摘要列表，按更新时间倒序排列。

### Response

```json
{
  "conversations": [
    {
      "id": "uuid",
      "title": "DDG 51 Destroyer 的主要特点是什么？",
      "created_at": "2026-06-16T08:03:59.004723+00:00",
      "updated_at": "2026-06-16T08:05:12.210000+00:00",
      "message_count": 2
    }
  ]
}
```

## POST `/api/conversations`

新建一个空对话记录。

### Response

```json
{
  "id": "uuid",
  "title": "新对话",
  "created_at": "2026-06-16T08:03:59.004723+00:00",
  "updated_at": "2026-06-16T08:03:59.004723+00:00",
  "message_count": 0
}
```

## GET `/api/conversations/{conversation_id}`

读取历史对话详情，包含用户消息、助手回答、RAG 路由、证据和 trace。

### Response

```json
{
  "id": "uuid",
  "title": "DDG 51 Destroyer 的主要特点是什么？",
  "created_at": "2026-06-16T08:03:59.004723+00:00",
  "updated_at": "2026-06-16T08:05:12.210000+00:00",
  "message_count": 2,
  "messages": [
    {
      "role": "user",
      "content": "DDG 51 Destroyer 的主要特点是什么？",
      "created_at": "2026-06-16T08:04:01.000000+00:00"
    },
    {
      "role": "assistant",
      "content": "根据文档证据...",
      "created_at": "2026-06-16T08:05:12.210000+00:00",
      "route": "answered",
      "rag_route": "hybrid",
      "rewritten_query": "DDG 51 Destroyer 主要特点",
      "sources": [],
      "kg_sources": [],
      "trace": ["safety_guard", "rewrite_query", "route_rag"]
    }
  ]
}
```

## DELETE `/api/conversations/{conversation_id}`

删除指定历史对话。

### Response

```json
{
  "status": "deleted"
}
```

## 错误约定

- `400`: 上传文件格式不支持或请求参数错误。
- `404`: 会话不存在。
- `503`: DeepSeek、SiliconFlow Embedding、Milvus 或 Neo4j 等外部服务不可用。
