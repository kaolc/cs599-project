# 数据集放置与格式说明

## 放置位置

将军事领域公开资料放入：

```text
data/raw/
```

支持递归子目录，例如：

```text
data/raw/
├── military_history/
│   └── campaign_notes.txt
├── theory/
│   └── joint_operations.md
└── equipment/
    └── public_equipment_intro.csv
```

## 支持格式

- `.txt`
- `.md`
- `.markdown`
- `.csv`
- `.json`
- `.jsonl`
- `.pdf`

当前版本会把文本类文件直接读取，把 PDF 文件通过 `pypdf` 抽取文本后切分，然后写入 Milvus 的 `MILVUS_COLLECTION`。若你的 JSON / CSV 字段结构比较复杂，后续可以在 `src/backend/services/document_loader.py` 中增加结构化解析逻辑。

注意：如果 PDF 是扫描图片版，没有可复制文本，`pypdf` 可能抽不出内容，需要先 OCR 成文本或使用 OCR 解析流程。

## 建议数据内容

建议优先使用公开、合规、可引用的数据，例如：

- 军事史与战例公开材料
- 国防教育材料
- 公开军事理论概念
- 公开装备基础介绍
- 法规政策与新闻通稿

不要放入涉密、内部、敏感或不可公开传播的资料。

## 入库方式

启动后端后调用：

```bash
curl -X POST http://localhost:8000/api/ingest ^
  -H "Content-Type: application/json" ^
  -d "{\"reset\": true}"
```

或在前端页面点击“数据入库”。

## Neo4j 图谱要求

图谱数据应提前写入 Neo4j。当前系统会检索节点属性中的以下字段：

```text
name, title, label, id, 名称, 名称_cn, type
```

如果你的实体名称字段不是这些，可以在 `src/backend/core/neo4j_client.py` 中调整 `props` 列表。

当前项目已接入军事知识图谱 schema，实体类型和关系类型定义在：

```text
src/backend/core/kg_schema.py
```

检索时会优先使用：

```text
n.type / m.type   节点实体类型
r.type            关系语义类型
```

例如用户问“某舰艇搭载了哪些武器”，系统会倾向过滤 `搭载武器`、`发射武器`、`兼容平台` 等关系；用户问“某装备有什么性能参数”，系统会倾向过滤 `具有参数` 关系。这比单纯全文匹配节点更稳定。
