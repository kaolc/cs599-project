# Architecture Spec

## 模块划分

| 模块 | 路径 | 职责 |
| --- | --- | --- |
| API 层 | `src/backend/main.py` | 提供健康检查、上传、入库、问答、历史对话接口 |
| 模型客户端 | `src/backend/core/siliconflow_client.py` | 调用 DeepSeek 官方 Chat API 和 SiliconFlow Embedding API |
| 文档处理 | `src/backend/services/document_loader.py` | 读取数据集、文本切分 |
| 向量索引 | `src/backend/core/milvus_store.py` | 写入 Milvus，执行文档向量相似度检索 |
| 图谱检索 | `src/backend/core/neo4j_client.py` | 从 Neo4j 检索实体关系和路径证据 |
| 图谱 Schema | `src/backend/core/kg_schema.py` | 定义军事实体类型、关系类型和问题意图到关系类型的映射 |
| Agent 图 | `src/backend/services/rag_graph.py` | 编排安全检查、查询改写、RAG 路由、检索、融合、生成、校验 |
| 会话记忆 | `src/backend/services/memory.py` | 保存多轮对话上下文、历史对话列表和助手回答元数据 |
| 前端 | `frontend/src/main.jsx` | 提供问答、上传知识库、重建索引、历史对话、来源展示页面 |

## LangGraph 状态

```text
question: 原始问题
conversation_id: 会话编号
history: 历史消息
route: answered / refused / insufficient_evidence
rag_route: vector / kg / hybrid / none
rewritten_query: 改写后的检索查询
entities: 图谱检索实体
sources: Top-K 文档证据
kg_sources: 图谱关系路径证据
answer: 最终回答
trace: 节点执行轨迹
```

会话历史中还会持久化助手消息的 `rag_route`、`rewritten_query`、`sources`、`kg_sources` 和 `trace`，用于前端恢复历史对话时继续展示证据链。

## 状态转移

```text
safety_guard
  ├── refused -> END
  └── continue -> rewrite_query -> route_rag
                                  ├── vector_retrieve
                                  ├── kg_retrieve
                                  └── hybrid_retrieve
                                      ↓
                                  fuse_evidence
                                  ├── insufficient -> END
                                  └── answer -> verify -> END
```

## 工具定义

- `vector_retrieve(query)`: 查询 Milvus 文档向量索引，返回 Top-K 文档证据。
- `kg_retrieve(question)`: 查询 Neo4j 知识图谱，返回实体关系路径证据。
- `hybrid_retrieve(question)`: 同时执行 Milvus 和 Neo4j 检索。
- `fuse_evidence(vector_hits, kg_hits)`: 合并、排序并格式化多源证据。
- `rewrite_query(question, history)`: 用 DeepSeek 把多轮问题改写成独立检索查询。
- `generate_answer(question, evidence)`: 基于证据生成带引用回答。
- `check_safety(question)`: 判断是否属于高风险操作性问题。
- `save_conversation_memory(conversation_id, message)`: 保存会话历史。

## 安全策略

系统默认只回答公开知识性问题。对武器制造、爆炸物制作、现实攻击、规避侦察、破坏通信等内容拒答，并引导用户转向国防教育、军事史、公开法规或基础概念。

## 图谱查询策略

当前版本采用模板化 Cypher 检索，不让 LLM 直接生成任意 Cypher。系统先抽取实体名，再根据军事知识图谱 schema 推断候选关系类型和实体类型，最后在 Neo4j 中检索 1 到 2 跳路径，用于降低查询幻觉和误操作风险。

Neo4j 中真实语义类型使用属性存储：

```text
n.type / m.type: 节点实体类型，例如 舰艇平台、导弹、雷达、性能参数
r.type: 关系类型，例如 搭载武器、具有参数、制造商、执行任务
```
