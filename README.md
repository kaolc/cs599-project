# 军事知识库 Agentic RAG 增强问答系统

## 项目简介

本项目面向公开军事领域资料，构建一个支持 Milvus 文档向量检索、Neo4j 知识图谱检索、RAG 路由、证据融合、可溯源回答、安全拒答和跨会话历史记录的 Agentic RAG 问答系统。系统用于课程项目演示、公开军事知识查询和国防教育类资料检索，不面向任何现实攻击或操作性军事用途。

## 方向

方向一：Agentic AI 原生开发。

## 技术栈

- AI IDE: Trae CN / Codex 辅助开发
- LLM: DeepSeek 官方 API
- Embedding: SiliconFlow Embedding 模型
- Agent 框架: LangGraph
- 后端: FastAPI
- 前端: Vite + React
- 向量数据库: Milvus
- 图数据库: Neo4j
- 评估: Benchmark JSONL + 自动评估脚本 + pytest
- 部署: Docker / Docker Compose

## 核心功能

- PDF / TXT / Markdown / CSV / JSON / JSONL 资料上传
- 文档切分、Embedding 生成、Milvus 向量入库
- Neo4j 军事知识图谱路径检索
- LangGraph 编排的 Agentic RAG 状态机
- 自动选择 `vector`、`kg` 或 `hybrid` 检索路线
- 文档证据 `[D1]` 与图谱证据 `[KG1]` 引用
- 图谱证据折叠/展开展示
- 多轮对话与历史会话管理
- 新建、打开、删除历史对话
- 安全拒答与 Agent 执行流程 trace 展示

## 目录结构

```text
cs599-project/
├── data/
│   ├── raw/                 # 军事领域公开 PDF / 文本资料
│   ├── eval/                # Benchmark 问题集
│   └── memory/              # 本地历史会话记录，已被 .gitignore 排除
├── docs/
│   ├── CS599_大作业报告.pdf   # 最终提交报告
│   ├── CS599_大作业报告_完善版.pdf
│   └── architecture.md      # 架构说明
├── src/
│   ├── backend/             # FastAPI 与 Agentic RAG 后端
│   ├── frontend/            # React 前端
│   ├── scripts/             # 连接检查与评估脚本
│   └── tests/               # 单元测试
├── requirements.txt
├── README.md
├── .gitignore
├── LICENSE
└── docker-compose.yml
```

## 环境搭建

1. 创建 Python 环境并安装依赖。

```bash
pip install -r requirements.txt
```

2. 配置环境变量。

```bash
cp .env.example .env
```

编辑 `.env`，填写 `DEEPSEEK_API_KEY`、`SILICONFLOW_API_KEY` 和 Neo4j 密码。DeepSeek 官方 API 用于大语言模型生成，SiliconFlow 用于 Embedding：

```env
DEEPSEEK_API_KEY=replace-with-your-deepseek-api-key
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_LLM_MODEL=deepseek-v4-flash

SILICONFLOW_API_KEY=replace-with-your-siliconflow-api-key
SILICONFLOW_BASE_URL=https://api.siliconflow.cn/v1
SILICONFLOW_EMBEDDING_MODEL=BAAI/bge-m3
MILVUS_URI=http://localhost:19530
MILVUS_DATABASE=military_rag
MILVUS_COLLECTION=military_chunks
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your-password
```

3. 放入数据集。

将公开军事领域资料放入 `data/raw/`，当前支持 `.pdf`、`.txt`、`.md`、`.markdown`、`.csv`、`.json`、`.jsonl`。如果 PDF 是扫描图片版，需要先 OCR。

4. 检查 Milvus 和 Neo4j 连接。

```bash
python src/scripts/check_connections.py
```

5. 启动后端。

```bash
uvicorn src.backend.main:app --reload --host 0.0.0.0 --port 8000
```

6. 启动前端。

```bash
cd src/frontend
npm install
npm run dev
```

打开 `http://localhost:5173`，可上传知识库、重建索引、开始问答并查看历史对话。

## API

- `GET /api/health`: 查看 API、Milvus、Neo4j 和 collection 状态
- `POST /api/upload`: 上传知识库文件到 `data/raw`
- `POST /api/ingest`: 从 `data/raw` 重建 Milvus 文档向量索引
- `POST /api/chat`: 进行多轮 Agentic RAG 问答
- `GET /api/conversations`: 获取历史对话列表
- `POST /api/conversations`: 新建对话
- `GET /api/conversations/{conversation_id}`: 读取历史对话详情
- `DELETE /api/conversations/{conversation_id}`: 删除历史对话

完整接口规格、Specs 文档、架构设计与测试评估见 `docs/CS599_大作业报告.pdf`。

## 测试与评估

```bash
pytest -q src/tests
python src/scripts/check_connections.py
python src/scripts/evaluate.py --file data/eval/benchmark.jsonl --api http://localhost:8000
```

测试与评估说明见 `docs/CS599_大作业报告.pdf`。当前本地 Milvus collection `military_chunks` 已入库 912 个文本 chunk，Neo4j 已连接军事知识图谱标签：`Entity`、`MilitaryFacility`、`Organization`、`WeaponEquipment`。

当前 benchmark 本地运行结果为 `10/10`，逐题结果保存在 `data/eval/results.jsonl`。

## 项目状态

- [x] Proposal
- [x] SDD 规格文档：Product Spec / Architecture Spec / API Spec
- [x] Milvus + Neo4j 多重 Agentic RAG 核心闭环
- [x] PDF 数据集读取与 Milvus 入库
- [x] React 前端、知识库上传、历史对话管理
- [x] Benchmark、自动评估脚本与单元测试
- [x] `docs/CS599_大作业报告.pdf`

## 学术与安全说明

本项目仅面向公开军事知识、国防教育、军事史和基础概念问答。系统内置安全拒答规则，不提供现实攻击、武器制造、规避侦察或其他可能造成现实伤害的操作性指导。

项目依赖 FastAPI、LangGraph、Milvus、Neo4j、React、Vite、lucide-react、pypdf、httpx、pytest 等开源软件。军事 PDF 数据集应仅使用公开可引用资料，并在最终报告中注明数据来源。
