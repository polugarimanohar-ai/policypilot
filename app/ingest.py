"""Document loading and heading-aware chunking."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

HEADING = re.compile(r"^#{1,3}\s+(.*)$")


@dataclass
class Chunk:
    id: int
    source: str
    section: str
    text: str

    @property
    def search_text(self) -> str:
        """Text used for indexing: the section title gives each chunk extra context."""
        return f"{self.section}. {self.text}"


def load_documents(docs_dir: Path) -> list[tuple[str, str]]:
    """Return (filename, text) for every .md / .txt / .pdf file in docs_dir."""
    docs: list[tuple[str, str]] = []
    for path in sorted(Path(docs_dir).glob("*")):
        if path.suffix in {".md", ".txt"}:
            docs.append((path.name, path.read_text(encoding="utf-8")))
        elif path.suffix == ".pdf":
            from pypdf import PdfReader  # lazy import

            reader = PdfReader(str(path))
            docs.append((path.name, "\n\n".join(page.extract_text() or "" for page in reader.pages)))
    return docs


def split_sections(text: str) -> list[tuple[str, str]]:
    """Split a document into (heading, body) sections."""
    sections: list[tuple[str, list[str]]] = [("Introduction", [])]
    for line in text.splitlines():
        match = HEADING.match(line)
        if match:
            sections.append((match.group(1).strip(), []))
        else:
            sections[-1][1].append(line)
    return [(h, "\n".join(body).strip()) for h, body in sections if "\n".join(body).strip()]


def chunk_text(text: str, max_chars: int = 700, overlap: int = 100) -> list[str]:
    """Split long text into overlapping windows, preferring sentence boundaries."""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= max_chars:
        return [text] if text else []
    chunks, start = [], 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        if end < len(text):
            cut = text.rfind(". ", start, end)
            if cut > start + max_chars // 2:
                end = cut + 1
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def build_chunks(docs: list[tuple[str, str]], max_chars: int = 700, overlap: int = 100) -> list[Chunk]:
    chunks: list[Chunk] = []
    for source, text in docs:
        for section, body in split_sections(text):
            for piece in chunk_text(body, max_chars, overlap):
                chunks.append(Chunk(id=len(chunks), source=source, section=section, text=piece))
    return chunks
