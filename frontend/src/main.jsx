import React from "react";
import { createRoot } from "react-dom/client";
import {
  Bot,
  Database,
  Loader2,
  MessageSquarePlus,
  RefreshCw,
  Send,
  ShieldCheck,
  Trash2,
  Upload,
  UserRound
} from "lucide-react";
import "./styles.css";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

function App() {
  const [health, setHealth] = React.useState(null);
  const [question, setQuestion] = React.useState("");
  const [conversationId, setConversationId] = React.useState(null);
  const [conversations, setConversations] = React.useState([]);
  const [messages, setMessages] = React.useState([]);
  const [loading, setLoading] = React.useState(false);
  const [ingesting, setIngesting] = React.useState(false);
  const [uploading, setUploading] = React.useState(false);
  const [error, setError] = React.useState("");
  const fileInputRef = React.useRef(null);

  React.useEffect(() => {
    refreshHealth();
    loadConversations();
  }, []);

  async function refreshHealth() {
    try {
      const response = await fetch(`${API_BASE}/api/health`);
      setHealth(await response.json());
    } catch {
      setHealth({
        status: "offline",
        api_ready: false,
        llm_ready: false,
        embedding_ready: false,
        milvus_connected: false,
        milvus_collection_exists: false,
        neo4j_connected: false
      });
    }
  }

  async function loadConversations() {
    try {
      const response = await fetch(`${API_BASE}/api/conversations`);
      const data = await response.json();
      if (response.ok) setConversations(data.conversations || []);
    } catch {
      setConversations([]);
    }
  }

  async function startConversation() {
    setError("");
    try {
      const response = await fetch(`${API_BASE}/api/conversations`, { method: "POST" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "新建对话失败");
      setConversationId(data.id);
      setMessages([]);
      setQuestion("");
      await loadConversations();
    } catch (err) {
      setError(err.message);
    }
  }

  async function openConversation(id) {
    if (loading || id === conversationId) return;
    setError("");
    try {
      const response = await fetch(`${API_BASE}/api/conversations/${id}`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "读取历史对话失败");
      setConversationId(data.id);
      setMessages((data.messages || []).map(normalizeMessage));
      setQuestion("");
    } catch (err) {
      setError(err.message);
    }
  }

  async function deleteConversation(event, id) {
    event.stopPropagation();
    if (loading) return;
    setError("");
    try {
      const response = await fetch(`${API_BASE}/api/conversations/${id}`, { method: "DELETE" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "删除对话失败");
      if (id === conversationId) {
        setConversationId(null);
        setMessages([]);
        setQuestion("");
      }
      await loadConversations();
    } catch (err) {
      setError(err.message);
    }
  }

  async function uploadKnowledgeBase(event) {
    const files = Array.from(event.target.files || []);
    event.target.value = "";
    if (!files.length) return;

    setUploading(true);
    setError("");
    const formData = new FormData();
    files.forEach((file) => formData.append("files", file));

    try {
      const response = await fetch(`${API_BASE}/api/upload`, {
        method: "POST",
        body: formData
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "上传失败");
      setMessages((prev) => [
        ...prev,
        {
          role: "system",
          content: `${data.message}\n上传完成后请点击“重建索引”，将新文件写入 Milvus。`,
          trace: ["upload"]
        }
      ]);
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  }

  async function ingest() {
    setIngesting(true);
    setError("");
    try {
      const response = await fetch(`${API_BASE}/api/ingest`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reset: true })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "入库失败");
      setMessages((prev) => [
        ...prev,
        { role: "system", content: data.message, sources: [], kgSources: [], trace: ["ingest"] }
      ]);
      await refreshHealth();
    } catch (err) {
      setError(err.message);
    } finally {
      setIngesting(false);
    }
  }

  async function ask(event) {
    event.preventDefault();
    const text = question.trim();
    if (!text || loading) return;

    setQuestion("");
    setLoading(true);
    setError("");
    setMessages((prev) => [...prev, { role: "user", content: text }]);

    try {
      const response = await fetch(`${API_BASE}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: text, conversation_id: conversationId })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "问答请求失败");
      setConversationId(data.conversation_id);
      setMessages((prev) => [...prev, normalizeMessage({ role: "assistant", content: data.answer, ...data })]);
      await loadConversations();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="app-shell">
      <aside className="side-panel">
        <div className="brand">
          <div className="brand-mark">
            <ShieldCheck size={26} />
          </div>
          <div>
            <h1>军事知识库 RAG</h1>
            <p>Milvus + Neo4j Agentic RAG</p>
          </div>
        </div>

        <nav className="primary-actions" aria-label="主要操作">
          <button onClick={startConversation} title="开始一个新的对话">
            <MessageSquarePlus size={18} />
            新建对话
          </button>
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading}
            title="上传 PDF、TXT、MD、CSV、JSON 或 JSONL 到 data/raw"
          >
            {uploading ? <Loader2 className="spin" size={18} /> : <Upload size={18} />}
            上传知识库
          </button>
          <input
            ref={fileInputRef}
            className="hidden-input"
            type="file"
            multiple
            accept=".pdf,.txt,.md,.markdown,.csv,.json,.jsonl"
            onChange={uploadKnowledgeBase}
          />
          <button onClick={ingest} disabled={ingesting} title="读取 data/raw 并重建 Milvus 向量索引">
            {ingesting ? <Loader2 className="spin" size={18} /> : <Database size={18} />}
            重建索引
          </button>
          <button onClick={refreshHealth} title="刷新后端健康状态">
            <RefreshCw size={18} />
            刷新状态
          </button>
        </nav>

        <section className="history-panel">
          <div className="panel-title">
            <h2>历史对话</h2>
            <span>{conversations.length}</span>
          </div>
          <div className="conversation-list">
            {conversations.length === 0 && <p className="empty-history">暂无历史记录</p>}
            {conversations.map((item) => (
              <button
                className={`conversation-item ${item.id === conversationId ? "active" : ""}`}
                key={item.id}
                onClick={() => openConversation(item.id)}
                title={item.title}
              >
                <span>
                  <strong>{item.title}</strong>
                  <small>{formatConversationMeta(item)}</small>
                </span>
                <span
                  className="delete-conversation"
                  role="button"
                  tabIndex={0}
                  title="删除对话"
                  onClick={(event) => deleteConversation(event, item.id)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" || event.key === " ") deleteConversation(event, item.id);
                  }}
                >
                  <Trash2 size={15} />
                </span>
              </button>
            ))}
          </div>
        </section>

        <section className="status">
          <h2>系统状态</h2>
          <Status label="API" ok={health?.status === "ok"} />
          <Status label="DeepSeek LLM" ok={health?.llm_ready} />
          <Status label="Embedding" ok={health?.embedding_ready} />
          <Status label="Milvus" ok={health?.milvus_connected} />
          <Status label="Collection" ok={health?.milvus_collection_exists} />
          <Status label="Neo4j" ok={health?.neo4j_connected} />
          {health?.milvus_database && (
            <p className="connection-note">
              {health.milvus_database}/{health.milvus_collection}
            </p>
          )}
        </section>

        {conversationId && <p className="conversation">当前会话：{conversationId.slice(0, 8)}</p>}

        <div className="tactical-footer" aria-hidden="true">
          <div className="signal-bars">
            <span />
            <span />
            <span />
            <span />
            <span />
          </div>
          <p>35°41′N 139°41′E</p>
          <small>TACTICAL DATA LINK / ACTIVE</small>
        </div>
      </aside>

      <section className="chat-panel">
        <header className="chat-header">
          <div>
            <h2>多重 RAG 问答</h2>
            <p>系统会自动选择文档向量检索、知识图谱检索或混合检索。</p>
          </div>
        </header>

        <div className="messages">
          {messages.length === 0 && (
            <div className="empty-state">
              <h2>开始一次可溯源的军事公开知识问答</h2>
              <p>新建对话后直接提问；历史会话会保存在左侧，可以随时打开或删除。</p>
            </div>
          )}

          {messages.map((message, index) => (
            <MessageBubble key={`${message.role}-${index}`} message={message} />
          ))}

          {loading && (
            <MessageBubble
              message={{
                role: "assistant",
                content: "正在检索、融合证据并生成回答..."
              }}
              loading
            />
          )}
        </div>

        {error && <div className="error">{error}</div>}

        <form className="composer" onSubmit={ask}>
          <textarea
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="例如：DDG 51 Destroyer 搭载了哪些武器系统和雷达？"
            rows={3}
          />
          <button type="submit" disabled={loading || !question.trim()} title="发送问题">
            <Send size={18} />
            发送
          </button>
        </form>
      </section>
    </main>
  );
}

function Status({ label, ok }) {
  return (
    <div className="status-row">
      <span>{label}</span>
      <strong className={ok ? "ok" : "bad"}>{ok ? "正常" : "未就绪"}</strong>
    </div>
  );
}

function normalizeMessage(message) {
  return {
    role: message.role,
    content: message.content || "",
    route: message.route,
    ragRoute: message.rag_route || message.ragRoute,
    rewrittenQuery: message.rewritten_query || message.rewrittenQuery,
    sources: message.sources || [],
    kgSources: message.kg_sources || message.kgSources || [],
    trace: message.trace || []
  };
}

function formatConversationMeta(item) {
  const count = item.message_count || 0;
  const time = item.updated_at ? new Date(item.updated_at).toLocaleString("zh-CN", { hour12: false }) : "";
  return `${count} 条消息${time ? ` / ${time}` : ""}`;
}

function renderContent(content = "") {
  const parts = String(content).split(/(\[(?:D|KG)\d+\])/g);
  return parts.map((part, index) =>
    /^\[(?:D|KG)\d+\]$/.test(part) ? (
      <strong className="citation" key={`${part}-${index}`}>
        {part}
      </strong>
    ) : (
      <React.Fragment key={index}>{part}</React.Fragment>
    )
  );
}

function MessageBubble({ message, loading = false }) {
  const isUser = message.role === "user";
  const isSystem = message.role === "system";
  return (
    <article className={`message-row ${message.role}`}>
      <div className={`avatar ${message.role}`}>
        {isUser ? <UserRound size={18} /> : <Bot size={18} />}
      </div>
      <div className={`bubble ${message.role}`}>
        <div className="bubble-label">{isUser ? "你" : isSystem ? "系统" : "助手"}</div>
        <div className="bubble-content">
          {loading && <Loader2 className="spin inline-icon" size={17} />}
          {renderContent(message.content)}
        </div>
        {message.rewrittenQuery && (
          <div className="meta-line">
            <strong>检索查询：</strong>
            {message.rewrittenQuery}
          </div>
        )}
        {message.ragRoute && (
          <div className="meta-line">
            <strong>RAG 路由：</strong>
            {message.ragRoute}
          </div>
        )}
        {message.trace?.length > 0 && (
          <div className="trace">
            <strong>流程：</strong>
            {message.trace.join(" -> ")}
          </div>
        )}
        {message.sources?.length > 0 && (
          <div className="sources">
            <strong>文档证据</strong>
            {message.sources.map((source, index) => (
              <details key={source.id}>
                <summary>
                  D{index + 1} / {source.title} / score {source.score}
                </summary>
                <p>{source.text}</p>
                <small>{source.path}</small>
              </details>
            ))}
          </div>
        )}
        {message.kgSources?.length > 0 && (
          <details className="sources kg evidence-group">
            <summary className="evidence-group-summary">
              <span>图谱证据</span>
              <small>{message.kgSources.length} 条</small>
            </summary>
            <div className="evidence-group-body">
              {message.kgSources.map((source, index) => (
                <details key={source.id}>
                  <summary>
                    KG{index + 1} / {source.title} / score {source.score}
                  </summary>
                  <p>{source.text}</p>
                  <small>
                    实体：{source.entities?.join("、") || "无"}；关系：
                    {source.relations?.join("、") || "无"}
                  </small>
                </details>
              ))}
            </div>
          </details>
        )}
      </div>
    </article>
  );
}

createRoot(document.getElementById("root")).render(<App />);
