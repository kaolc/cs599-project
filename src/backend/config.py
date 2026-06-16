from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def _path_from_env(name: str, default: str) -> Path:
    value = os.getenv(name, default)
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


@dataclass(frozen=True)
class Settings:
    app_env: str = os.getenv("APP_ENV", "dev")
    deepseek_api_key: str = os.getenv("DEEPSEEK_API_KEY", "")
    deepseek_base_url: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    llm_model: str = os.getenv("DEEPSEEK_LLM_MODEL", "deepseek-v4-flash")
    siliconflow_api_key: str = os.getenv("SILICONFLOW_API_KEY", "")
    siliconflow_base_url: str = os.getenv("SILICONFLOW_BASE_URL", "https://api.siliconflow.cn/v1")
    embedding_model: str = os.getenv("SILICONFLOW_EMBEDDING_MODEL", "BAAI/bge-m3")
    data_raw_dir: Path = _path_from_env("DATA_RAW_DIR", "data/raw")
    vector_store_path: Path = _path_from_env("VECTOR_STORE_PATH", "data/index/military_rag_store.json")
    memory_store_path: Path = _path_from_env("MEMORY_STORE_PATH", "data/memory/conversations.json")
    milvus_uri: str = os.getenv("MILVUS_URI", "http://localhost:19530")
    milvus_database: str = os.getenv("MILVUS_DATABASE", "military_rag")
    milvus_token: str = os.getenv("MILVUS_TOKEN", "")
    milvus_collection: str = os.getenv("MILVUS_COLLECTION", "military_chunks")
    neo4j_uri: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_username: str = os.getenv("NEO4J_USERNAME", "neo4j")
    neo4j_password: str = os.getenv("NEO4J_PASSWORD", "")
    neo4j_database: str = os.getenv("NEO4J_DATABASE", "neo4j")
    top_k: int = int(os.getenv("TOP_K", "5"))
    kg_top_k: int = int(os.getenv("KG_TOP_K", "10"))
    max_context_chars: int = int(os.getenv("MAX_CONTEXT_CHARS", "6000"))
    request_timeout_seconds: int = int(os.getenv("REQUEST_TIMEOUT_SECONDS", "60"))

    @property
    def api_ready(self) -> bool:
        return self.llm_ready and self.embedding_ready

    @property
    def llm_ready(self) -> bool:
        return bool(self.deepseek_api_key and self.deepseek_api_key != "replace-with-your-deepseek-api-key")

    @property
    def embedding_ready(self) -> bool:
        return bool(
            self.siliconflow_api_key
            and self.siliconflow_api_key not in {"replace-with-your-api-key", "replace-with-your-siliconflow-api-key"}
        )

    @property
    def milvus_ready(self) -> bool:
        return bool(self.milvus_uri and self.milvus_database and self.milvus_collection)

    @property
    def neo4j_ready(self) -> bool:
        return bool(self.neo4j_uri and self.neo4j_username and self.neo4j_password)


settings = Settings()
