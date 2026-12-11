import re
from pathlib import Path
from typing import List
from pydantic import BaseModel
from pypdf import PdfReader


class DocumentChunk(BaseModel):
    """Structured schema for an indexed evidence chunk."""
    chunk_id: str
    source_file: str
    text: str
    reliability_weight: float


def get_source_reliability(filename: str) -> float:
    """Assigns a trust weight based on document type (Official/Study > Blog)."""
    name = filename.lower()
    if "official" in name or "report" in name or "study" in name:
        return 1.0
    if "blog" in name or "forum" in name:
        return 0.6
    return 0.8


def read_file_text(file_path: Path) -> str:
    """Extracts raw text from .txt or .pdf files."""
    if file_path.suffix.lower() == ".txt":
        return file_path.read_text(encoding="utf-8")
    elif file_path.suffix.lower() == ".pdf":
        reader = PdfReader(str(file_path))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(pages)
    return ""


def load_and_chunk_corpus(corpus_dir: str = "data/corpus") -> List[DocumentChunk]:
    """Loads all approved documents and splits them into clean evidence chunks."""
    corpus_path = Path(corpus_dir)
    if not corpus_path.exists():
        raise FileNotFoundError(f"Corpus directory not found: {corpus_dir}")

    chunks: List[DocumentChunk] = []

    for file_path in sorted(corpus_path.iterdir()):
        if file_path.suffix.lower() not in {".txt", ".pdf"}:
            continue

        raw_text = read_file_text(file_path)
        # Split by blank lines into self-contained factual paragraphs
        paragraphs = [
            re.sub(r"\s+", " ", p).strip()
            for p in raw_text.split("\n\n")
            if p.strip()
        ]

        reliability = get_source_reliability(file_path.name)

        for idx, para in enumerate(paragraphs):
            chunk = DocumentChunk(
                chunk_id=f"{file_path.name}#chunk_{idx}",
                source_file=file_path.name,
                text=para,
                reliability_weight=reliability,
            )
            chunks.append(chunk)

    return chunks


if __name__ == "__main__":
    loaded_chunks = load_and_chunk_corpus()
    print(f"Loaded {len(loaded_chunks)} chunks successfully.\n")
    for c in loaded_chunks[:3]:
        print(f"[{c.chunk_id}] (Trust: {c.reliability_weight}) -> {c.text}\n")