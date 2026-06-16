from src.backend.core.text_splitter import split_text, tokenize_for_keyword


def test_split_text_returns_overlapped_chunks_for_long_paragraph() -> None:
    text = "甲" * 1200
    chunks = split_text(text, chunk_size=500, overlap=50)
    assert len(chunks) == 3
    assert chunks[0][-50:] == chunks[1][:50]


def test_tokenize_for_chinese_keywords() -> None:
    tokens = tokenize_for_keyword("信息化战争与联合作战")
    assert "信息" in tokens
    assert "联合作" in tokens
