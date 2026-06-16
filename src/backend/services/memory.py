from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.backend.config import settings


class ConversationMemory:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or settings.memory_store_path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("{}", encoding="utf-8")

    def _read(self) -> dict:
        return json.loads(self.path.read_text(encoding="utf-8") or "{}")

    def _write(self, data: dict) -> None:
        self.path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def ensure_conversation(self, conversation_id: str | None) -> str:
        data = self._read()
        if conversation_id and conversation_id in data:
            return conversation_id
        new_id = conversation_id or str(uuid.uuid4())
        now = self._now()
        data.setdefault(new_id, {"created_at": now, "updated_at": now, "messages": []})
        self._write(data)
        return new_id

    def create_conversation(self) -> dict[str, Any]:
        data = self._read()
        conversation_id = str(uuid.uuid4())
        now = self._now()
        data[conversation_id] = {"created_at": now, "updated_at": now, "messages": []}
        self._write(data)
        return self._summary(conversation_id, data[conversation_id])

    def list_conversations(self) -> list[dict[str, Any]]:
        data = self._read()
        summaries = [self._summary(conversation_id, item) for conversation_id, item in data.items()]
        return sorted(summaries, key=lambda item: item["updated_at"], reverse=True)

    def get_conversation(self, conversation_id: str) -> dict[str, Any] | None:
        data = self._read()
        item = data.get(conversation_id)
        if not item:
            return None
        return {
            **self._summary(conversation_id, item),
            "messages": item.get("messages", []),
        }

    def delete_conversation(self, conversation_id: str) -> bool:
        data = self._read()
        if conversation_id not in data:
            return False
        del data[conversation_id]
        self._write(data)
        return True

    def history(self, conversation_id: str, limit: int = 6) -> list[dict[str, str]]:
        data = self._read()
        messages = data.get(conversation_id, {}).get("messages", [])[-limit:]
        return [{"role": item.get("role", ""), "content": item.get("content", "")} for item in messages]

    def append(self, conversation_id: str, role: str, content: str, metadata: dict[str, Any] | None = None) -> None:
        data = self._read()
        now = self._now()
        data.setdefault(conversation_id, {"created_at": now, "updated_at": now, "messages": []})
        message = {"role": role, "content": content, "created_at": now}
        if metadata:
            message.update(metadata)
        data[conversation_id]["messages"].append(message)
        data[conversation_id]["updated_at"] = now
        self._write(data)

    @staticmethod
    def _summary(conversation_id: str, item: dict[str, Any]) -> dict[str, Any]:
        messages = item.get("messages", [])
        title = "新对话"
        for message in messages:
            if message.get("role") == "user" and message.get("content"):
                title = str(message["content"]).strip().replace("\n", " ")
                if len(title) > 28:
                    title = f"{title[:28]}..."
                break
        return {
            "id": conversation_id,
            "title": title,
            "created_at": item.get("created_at", ""),
            "updated_at": item.get("updated_at") or item.get("created_at", ""),
            "message_count": len(messages),
        }

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()
