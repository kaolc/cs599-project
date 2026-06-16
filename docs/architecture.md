# 系统架构说明

## 总体目标

系统目标是把军事领域公开文档数据集和 Neo4j 军事知识图谱转化为可交互、可溯源、可评估的多重 Agentic RAG 问答服务。系统不追求开放闲聊，而是优先保证回答依据、检索链路、图谱关系和安全边界。

## 架构图

```mermaid
flowchart LR
    U["用户"] --> UI["React 前端"]
    UI --> API["FastAPI API"]
    API --> G["LangGraph RAG 状态图"]
    G --> S["安全检查节点"]
    S --> Q["查询改写节点"]
    Q --> Router["RAG 路由节点"]
    Router --> VR["Vector RAG"]
    Router --> KGR["KG RAG"]
    Router --> HR["Hybrid RAG"]
    VR --> E["SiliconFlow Embedding"]
    E --> V["Milvus 文档向量库"]
    KGR --> N["Neo4j 知识图谱"]
    HR --> V
    HR --> N
    V --> F["证据融合"]
    N --> F
    F --> A["DeepSeek 答案生成"]
    A --> C["引用与一致性校验"]
    C --> API
    API --> UI
    API --> M["会话记忆 JSON"]
    D["data/raw 军事资料"] --> I["入库服务"]
    I --> E
    I --> V
```

## Agent 交互流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant API as FastAPI
    participant Guard as 安全检查
    participant Rewrite as 查询改写 Agent
    participant Router as RAG 路由
    participant Milvus as Milvus
    participant Neo4j as Neo4j
    participant LLM as DeepSeek
    participant Verify as 校验节点

    User->>API: 提交问题
    API->>Guard: 判断是否高风险
    alt 高风险
        Guard-->>API: 拒答
    else 可回答
        Guard->>Rewrite: 结合历史改写查询
        Rewrite->>Router: 判断 vector / kg / hybrid
        Router->>Milvus: 文档向量检索
        Router->>Neo4j: 图谱路径检索
        Milvus-->>LLM: 返回文档证据
        Neo4j-->>LLM: 返回图谱证据
        LLM->>Verify: 生成带引用回答
        Verify-->>API: 检查引用与答案状态
    end
    API-->>User: 返回回答、来源、执行轨迹
```

## 数据流设计

1. 数据文件放入 `data/raw/`。
2. 入库服务读取文本，按段落切分为 chunk。
3. 调用 SiliconFlow Embedding 接口生成向量。
4. 将 chunk、来源路径、标题、向量写入 Milvus collection。
5. 用户提问时，系统先进行安全检查和查询改写。
6. RAG Router 判断使用 Milvus 文档 RAG、Neo4j 图谱 RAG 或 Hybrid RAG。
7. Milvus 返回 Top-K 文档证据，Neo4j 返回 1 到 2 跳关系路径。
8. 文档证据与图谱证据融合后进入 DeepSeek 上下文。
9. 输出答案、文档引用、图谱路径和 Agent trace。

## 可扩展点

- 将 Milvus 单机部署升级为集群或 Zilliz Cloud。
- 增加 MCP 工具，例如联网资料核验、PDF 解析、知识库增量更新。
- 增加多 Agent：检索 Agent、军事术语解释 Agent、事实校验 Agent、安全合规 Agent。
- 增加 LLMOps：请求日志、Token 成本、检索命中率、拒答准确率和人工评分面板。
