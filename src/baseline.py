import sys
import time
from pathlib import Path
from typing import List
from pydantic import BaseModel
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.ingest import DocumentChunk, load_and_chunk_corpus


class BaselineResponse(BaseModel):
    """Output from a naive single-pass retrieval baseline without verification."""
    query: str
    status: str
    answer: str
    citations: List[str]
    latency_ms: float


class SinglePassBaseline:
    """
    Naive single-pass retriever:
    - No query decomposition for multi-part questions
    - No source reliability weighting
    - No logic rules or abstention threshold (always outputs top-1 chunk)
    """

    def __init__(self, chunks: List[DocumentChunk]):
        self.chunks = chunks
        self.vectorizer = TfidfVectorizer(lowercase=True)
        self.doc_matrix = self.vectorizer.fit_transform([c.text for c in chunks])

    def run(self, query: str) -> BaselineResponse:
        start_time = time.perf_counter()

        q_vec = self.vectorizer.transform([query])
        scores = cosine_similarity(q_vec, self.doc_matrix).flatten()
        best_idx = int(scores.argmax())
        best_chunk = self.chunks[best_idx]

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

        # Naive baseline blindly assumes top-1 match supports the query
        return BaselineResponse(
            query=query,
            status="FULLY_SUPPORTED",
            answer=f"{best_chunk.text} [{best_chunk.chunk_id}]",
            citations=[best_chunk.chunk_id],
            latency_ms=elapsed_ms,
        )


if __name__ == "__main__":
    chunks = load_and_chunk_corpus()
    baseline = SinglePassBaseline(chunks)
    res = baseline.run("What is the nuclear fusion reactor power output in Antarctica?")
    print(f"Baseline Status: {res.status} (Hallucinated Citation: {res.citations})")