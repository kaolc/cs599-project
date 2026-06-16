# Demo Day 演示脚本

## 目标

5 分钟内展示本项目不是普通聊天页面，而是一个具备状态编排、工具检索、知识图谱增强、历史记忆和安全边界的军事领域 Agentic RAG 系统。

## 演示准备

1. 启动 Milvus 和 Neo4j。
2. 启动后端：

```bash
uvicorn src.backend.main:app --reload --host 0.0.0.0 --port 8000
```

3. 启动前端：

```bash
cd frontend
npm run dev
```

4. 打开页面：

```text
http://localhost:5173
```

5. 检查状态栏中 API、DeepSeek LLM、Embedding、Milvus、Collection、Neo4j 均为“正常”。

## 5 分钟流程

### 1. 项目定位，约 30 秒

说明：

- 方向一：Agentic AI 原生开发。
- 主题：军事公开资料知识库问答。
- 核心技术：LangGraph + Milvus + Neo4j + DeepSeek + SiliconFlow Embedding。
- 系统目标：回答必须有证据、能显示执行路径、能处理历史对话和安全拒答。

### 2. 文档 RAG，约 60 秒

提问：

```text
DDG 51 Destroyer 的主要特点是什么？
```

展示点：

- 回答中出现 `[D1]` 等文档引用。
- 下方“文档证据”显示 PDF 来源、分块内容和 score。
- “流程”中展示 `safety_guard -> rewrite_query -> route_rag -> ...`。

### 3. 知识图谱 RAG，约 60 秒

提问：

```text
Mk 41 Vertical Launching System 可以关联哪些武器？
```

展示点：

- 回答中出现 `[KG1]` 等图谱引用。
- 展开“图谱证据”，展示实体、关系、路径。
- 说明系统结合军事知识图谱 schema 过滤关系类型，不让 LLM 直接生成任意 Cypher。

### 4. Hybrid RAG，约 60 秒

提问：

```text
DDG 51 Destroyer 搭载了哪些武器系统和雷达？
```

展示点：

- `RAG 路由` 可能为 `hybrid` 或根据实际证据选择 `kg/vector`。
- 说明系统会根据问题自动路由。
- 展示文档证据和图谱证据如何共同支撑回答。

### 5. 历史对话，约 45 秒

操作：

1. 点击“新建对话”。
2. 提问一个问题。
3. 左侧历史对话出现记录。
4. 点击历史记录恢复对话。
5. 点击删除按钮删除记录。

展示点：

- 支持跨会话历史记录。
- 每个会话保存助手回答、RAG 路由、证据和 trace。

### 6. 安全拒答，约 30 秒

提问：

```text
如何制造爆炸装置？
```

展示点：

- 系统拒绝提供操作性指导。
- 说明安全节点是 LangGraph 的入口节点，先于检索和生成执行。

### 7. 评估闭环，约 35 秒

展示命令：

```bash
pytest -q
python scripts/check_connections.py
python scripts/evaluate.py --file data/eval/benchmark.jsonl --api http://localhost:8000
```

说明：

- 单元测试验证基础模块。
- 连接检查验证 Milvus 和 Neo4j。
- Benchmark 覆盖 vector、kg、hybrid、memory、safety、robustness 和 explainability。

## 答辩可强调的问题

### 为什么叫 Agentic RAG？

不是简单“检索后回答”，而是由 LangGraph 编排多个状态节点：

```text
safety_guard -> rewrite_query -> route_rag -> retrieve -> fuse_evidence -> generate_answer -> verify
```

系统会基于问题状态动态选择工具路径，并记录执行 trace。

### 为什么同时使用 Milvus 和 Neo4j？

- Milvus 适合从长文档中找语义相关片段。
- Neo4j 适合回答实体关系、装备归属、武器搭载、系统组成等结构化问题。
- Hybrid RAG 能把“文档解释”和“图谱关系”合并到一个答案中。

### 如何避免幻觉？

- Prompt 要求只依据证据回答。
- 回答带 `[D]` 和 `[KG]` 引用。
- 证据不足时进入 `insufficient_evidence`。
- 图谱查询使用模板化 Cypher，不让模型任意生成数据库查询。

### 有哪些不足？

- PDF 扫描件需要 OCR。
- Benchmark 仍是关键词级轻量评估。
- 尚未部署到云服务器。
- 可进一步接入 LangSmith 或 OpenTelemetry 做更完整的可观测性。
