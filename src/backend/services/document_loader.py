from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader

from src.backend.core.text_splitter import split_text


SUPPORTED_SUFFIXES = {".txt", ".md", ".markdown", ".csv", ".json", ".jsonl", ".pdf"}


def load_text_file(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def load_pdf_file(path: Path) -> str:
    reader = PdfReader(str(path))
    pages: list[str] = []
    for index, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            pages.append(f"[Page {index}]\n{text.strip()}")
    return "\n\n".join(pages)


def load_document_file(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        return load_pdf_file(path)
    return load_text_file(path)


def iter_documents(data_dir: Path) -> list[tuple[str, Path, str]]:
    if not data_dir.exists():
        return []
    documents: list[tuple[str, Path, str]] = []
    for path in sorted(data_dir.rglob("*")):
        if not path.is_file() or path.name.startswith("."):
            continue
        if path.suffix.lower() not in SUPPORTED_SUFFIXES:
            continue
        try:
            text = load_document_file(path)
        except Exception:
            text = ""
        if text.strip():
            documents.append((path.stem, path, text))
    return documents


def chunk_document(text: str) -> list[str]:
    return split_text(text, chunk_size=900, overlap=160)
