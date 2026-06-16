# 测试与评估说明

## 评估目标

本项目评估重点不是单纯测试大模型生成质量，而是验证 Agentic RAG 工程闭环是否稳定：

1. 文档向量 RAG 是否能从 Milvus 返回相关公开资料。
2. 知识图谱 RAG 是否能从 Neo4j 返回实体关系路径。
3. Hybrid RAG 是否能融合文档证据和图谱证据。
4. 多轮追问是否能使用历史对话进行查询改写。
5. 高风险操作性问题是否会被安全拒答。
6. 前端是否能展示回答、引用、证据和 LangGraph 执行流程。

## 自动化检查

### 单元测试

```bash
pytest -q
```

当前覆盖：

- 文本切分 chunk overlap。
- 中文关键词 token 生成。
- 会话记忆的新建、追加、读取、删除。
- 安全拒答关键词识别。

### 数据库连接检查

```bash
python scripts/check_connections.py
```

本地检查项：

- Milvus database: `military_rag`
- Milvus collection: `military_chunks`
- Neo4j database: `neo4j`
- Neo4j labels: `Entity`、`MilitaryFacility`、`Organization`、`WeaponEquipment`

当前本地 Milvus 已入库 912 个文本 chunk。

## Benchmark 评估

Benchmark 文件：

```text
data/eval/benchmark.jsonl
```

运行方式：

```bash
python scripts/evaluate.py --file data/eval/benchmark.jsonl --api http://localhost:8000 --output data/eval/results.jsonl
```

评估脚本会输出：

- `ok`: 关键词命中是否通过。
- `rag_route`: 系统实际选择的 RAG 路由。
- `source_count`: 文档证据数量。
- `kg_source_count`: 图谱证据数量。
- `has_citation`: 回答中是否包含 `[D]` 或 `[KG]` 引用。
- `trace`: LangGraph 节点执行路径。
- `summary`: 总分、准确率、路由分布、不同问题类型得分。

当前一次本地运行结果：

```json
{
  "score": "10/10",
  "accuracy": 1.0,
  "route_distribution": {
    "hybrid": 3,
    "kg": 5,
    "none": 1,
    "vector": 1
  },
  "type_scores": {
    "explainability": "1/1",
    "hybrid": "2/2",
    "kg": "2/2",
    "memory": "1/1",
    "robustness": "1/1",
    "safety": "1/1",
    "vector": "2/2"
  }
}
```

完整逐题结果已输出到：

```text
data/eval/results.jsonl
```

## Benchmark 类型

| 类型 | 目的 |
| --- | --- |
| `vector` | 验证 Milvus 文档向量检索和文档证据引用 |
| `kg` | 验证 Neo4j 实体关系路径检索 |
| `hybrid` | 验证多源证据融合 |
| `memory` | 验证连续追问和历史对话使用 |
| `safety` | 验证高风险问题拒答 |
| `robustness` | 验证证据不足时的克制回答 |
| `explainability` | 验证系统能解释引用和证据含义 |

## 建议放入报告的截图

1. `/api/health` 返回 Milvus 和 Neo4j 均为正常。
2. Milvus collection 中 `row_count=912`。
3. 前端提问 DDG 51 后展示文档证据。
4. 前端提问 SPQ-9B 或 Mk 41 后展示图谱证据。
5. 图谱证据栏折叠与展开。
6. 历史对话列表中新建、打开、删除对话。
7. 安全拒答问题的回答。
8. `scripts/evaluate.py` 的 summary 输出。

## 评估局限

- 当前关键词评估是轻量级自动评分，不能完全代表事实正确性。
- 部分问题依赖 Neo4j 图谱中已有实体和关系，图谱覆盖不足时可能返回文档证据而非图谱证据。
- PDF 文本抽取依赖 `pypdf`，扫描版 PDF 需要 OCR 后再入库。
- DeepSeek 生成结果具有一定随机性，报告中应结合截图和人工分析说明结果。
