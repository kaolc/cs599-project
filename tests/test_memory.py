from src.backend.services.memory import ConversationMemory


def test_conversation_memory_create_read_append_delete(tmp_path) -> None:
    memory = ConversationMemory(tmp_path / "conversations.json")

    created = memory.create_conversation()
    conversation_id = created["id"]

    memory.append(conversation_id, "user", "DDG 51 Destroyer 的主要特点是什么？")
    memory.append(
        conversation_id,
        "assistant",
        "DDG 51 是阿利伯克级驱逐舰。",
        {"rag_route": "vector", "trace": ["safety_guard", "vector_retrieve"]},
    )

    detail = memory.get_conversation(conversation_id)
    assert detail is not None
    assert detail["message_count"] == 2
    assert detail["title"].startswith("DDG 51")
    assert detail["messages"][-1]["rag_route"] == "vector"

    summaries = memory.list_conversations()
    assert summaries[0]["id"] == conversation_id

    assert memory.delete_conversation(conversation_id) is True
    assert memory.get_conversation(conversation_id) is None


def test_history_returns_compact_role_content_pairs(tmp_path) -> None:
    memory = ConversationMemory(tmp_path / "conversations.json")
    conversation = memory.create_conversation()
    conversation_id = conversation["id"]

    memory.append(conversation_id, "user", "第一问")
    memory.append(conversation_id, "assistant", "第一答", {"sources": [{"id": "ignored"}]})

    assert memory.history(conversation_id) == [
        {"role": "user", "content": "第一问"},
        {"role": "assistant", "content": "第一答"},
    ]
