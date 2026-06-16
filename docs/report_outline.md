# CS599 大作业报告提纲

> 说明：本文件是最终 PDF 报告的写作提纲，不等同于最终提交的 `docs/CS599_大作业报告.pdf`。

## 封面页

- 课程名称：企业级应用软件设计与开发
- 项目名称：军事知识库 Agentic RAG 增强问答系统
- 方向：方向一：Agentic AI 原生开发
- 学号：
- 姓名：
- 专业：
- 指导教师：戚欣
- 提交日期：2026 年 6 月 22 日

## 一、选题背景与设计思想

- 军事公开资料分散，普通搜索缺少语义整合和来源追踪。
- 通用大模型容易幻觉，军事领域更需要安全边界和证据约束。
- 项目通过 Milvus 文档向量 RAG、Neo4j 知识图谱 RAG、RAG 路由、证据融合、引用输出和安全拒答构建完整工程闭环。
- 项目价值：面向公开军事知识、国防教育和课程演示，提供可追溯、可解释、可评估的问答系统。

## 二、Specs 规格文档

- Product Spec：`docs/specs/product_spec.md`
- Architecture Spec：`docs/specs/architecture_spec.md`
- API Spec：`docs/specs/api_spec.md`
- 说明 SDD 如何约束产品目标、模块边界、接口设计和演示范围。

## 三、系统架构与设计

- 总体架构图：React → FastAPI → LangGraph → Milvus / Neo4j → DeepSeek。
- Agent 状态转移：`safety_guard -> rewrite_query -> route_rag -> retrieve -> fuse_evidence -> generate_answer -> verify`。
- 数据流设计：PDF / 文本资料 → chunk → embedding → Milvus；Neo4j 图谱提前构建并按 schema 检索。
- 证据链设计：文档证据 `[D]`，图谱证据 `[KG]`，前端展示 trace。

## 四、关键实现与代码展示

- DeepSeek 官方 OpenAI-compatible Chat API 与 SiliconFlow Embedding 调用：`src/backend/core/siliconflow_client.py`
- LangGraph 状态图：`src/backend/services/rag_graph.py`
- Milvus 向量索引：`src/backend/core/milvus_store.py`
- Neo4j schema-aware 图谱检索：`src/backend/core/neo4j_client.py`、`src/backend/core/kg_schema.py`
- PDF 文档解析与切分：`src/backend/services/document_loader.py`
- 历史对话管理：`src/backend/services/memory.py`
- FastAPI 接口：`src/backend/main.py`
- React 前端：`frontend/src/main.jsx`

## 五、测试与评估

- 单元测试：文本切分、关键词处理、会话记忆、安全拒答。
- 连接测试：Milvus、Neo4j。
- Benchmark：`data/eval/benchmark.jsonl`
- 自动评估脚本：`scripts/evaluate.py`
- 评估维度：vector、kg、hybrid、memory、safety、robustness、explainability。
- Demo 截图建议见 `docs/evaluation.md`。

## 六、系统升级与扩展

- 接入 LangSmith / OpenTelemetry 做完整 tracing。
- 增加 OCR 管道处理扫描版 PDF。
- 增加多 Agent 协作：检索 Agent、图谱 Agent、事实校验 Agent、安全合规 Agent。
- 增加云部署和公开演示 URL。
- 将关键词评估升级为人工标注集或 LLM-as-judge。
- 接入 MCP 工具，如网页事实核查、报告生成、数据同步。

## 七、课程总结

- 从代码实现转向规格驱动和 Agent 编排。
- 对 AI 原生应用开发、工具调用、RAG 评估闭环的理解。
- 对课程的建议：增加 LLMOps、部署、评估体系和真实企业 Agent 案例的实操。
