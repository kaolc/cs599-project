from __future__ import annotations

from pathlib import Path
import sys

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.backend.config import settings
from src.backend.core.milvus_store import MilvusVectorStore
from src.backend.core.neo4j_client import Neo4jKnowledgeGraph


def main() -> None:
    load_dotenv(Path(".env"))

    print("Milvus")
    print(f"  uri: {settings.milvus_uri}")
    print(f"  database: {settings.milvus_database}")
    print(f"  collection: {settings.milvus_collection}")
    try:
        store = MilvusVectorStore()
        print(f"  databases: {store.list_databases()}")
        collections = store.list_collections()
        print("  connection: OK")
        print(f"  collections: {collections}")
        print(f"  target exists: {settings.milvus_collection in collections}")
    except Exception as exc:
        print("  connection: FAILED")
        print(f"  error: {type(exc).__name__}: {exc}")

    print("Neo4j")
    print(f"  uri: {settings.neo4j_uri}")
    print(f"  database: {settings.neo4j_database}")
    try:
        kg = Neo4jKnowledgeGraph()
        print(f"  connection: {'OK' if kg.verify() else 'FAILED'}")
        print(f"  labels: {kg.labels()}")
        kg.close()
    except Exception as exc:
        print("  connection: FAILED")
        print(f"  error: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()
