import re
import sys
from pathlib import Path
from typing import List, Set
import faiss
import numpy as np
from pydantic import BaseModel
from sklearn.feature_extraction.text import TfidfVectorizer

# Allow running both `py src/search.py` and `py -m src.search`
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.ingest import DocumentChunk, load_and_chunk_corpus


STOPWORDS: Set[str] = {
    "the", "is", "in", "at", "of", "on", "and", "a", "to", "for", "with",
    "by", "as", "are", "was", "were", "that", "this", "it", "from", "or",
    "an", "be", "what", "how", "much", "many", "does", "do", "did", "why",
    "when", "where", "who", "which", "can", "could", "would", "should",
    "tell", "me", "about", "explain", "describe", "give", "please", "details",
    "information", "their", "there", "its", "into", "also", "have", "has", "had"
}

class ScoredEvidence(BaseModel):
    """Represents a retrieved chunk along with its heuristic score breakdown."""
    chunk: DocumentChunk
    semantic_similarity: float
    keyword_overlap: float
    heuristic_score: float


def extract_keywords(text: str) -> Set[str]:
    """Extracts meaningful lowercase keywords excluding common stopwords."""
    tokens = re.findall(r"\b[a-z0-9%]{2,}\b", text.lower())
    return {t for t in tokens if t not in STOPWORDS}


class HeuristicEvidenceRetriever:
    """
    Combines FAISS vector search with a custom multi-factor Heuristic Search
    scorer to rank the most reliable and relevant evidence passages.
    """

    def __init__(self, chunks: List[DocumentChunk]):
        if not chunks:
            raise ValueError("Cannot build search index from an empty chunk list.")

        self.chunks = chunks
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), lowercase=True)

        corpus_texts = [c.text for c in chunks]
        tfidf_matrix = self.vectorizer.fit_transform(corpus_texts).toarray().astype("float32")

        # Normalize vectors so Inner Product equals Cosine Similarity
        faiss.normalize_L2(tfidf_matrix)

        dimension = tfidf_matrix.shape[1]
        self.index = faiss.IndexFlatIP(dimension)
        self.index.add(tfidf_matrix)

    def _compute_keyword_overlap(self, query: str, passage: str) -> float:
        """Calculates ratio of query keywords present in the candidate passage."""
        q_words = extract_keywords(query)
        if not q_words:
            return 0.0
        p_words = extract_keywords(passage)
        matched = q_words.intersection(p_words)
        return len(matched) / len(q_words)

    def search(self, query: str, top_k: int = 3) -> List[ScoredEvidence]:
        """
        Retrieves candidate nodes via FAISS and re-ranks them using the
        domain heuristic function:
        h(q, c) = 0.50 * semantic_sim + 0.30 * keyword_overlap + 0.20 * reliability
        """
        query_vec = self.vectorizer.transform([query]).toarray().astype("float32")
        faiss.normalize_L2(query_vec)

        # Fetch a wider candidate pool from FAISS before heuristic re-ranking
        candidate_pool_size = min(len(self.chunks), max(top_k * 2, 5))
        similarities, indices = self.index.search(query_vec, candidate_pool_size)

        scored_results: List[ScoredEvidence] = []

        for sim, idx in zip(similarities[0], indices[0]):
            if idx < 0:
                continue

            chunk = self.chunks[int(idx)]
            semantic_sim = float(max(0.0, sim))
            kw_overlap = self._compute_keyword_overlap(query, chunk.text)

            # Custom Heuristic Evaluation Score
            heuristic = (
                0.50 * semantic_sim
                + 0.30 * kw_overlap
                + 0.20 * chunk.reliability_weight
            )

            scored_results.append(
                ScoredEvidence(
                    chunk=chunk,
                    semantic_similarity=round(semantic_sim, 4),
                    keyword_overlap=round(kw_overlap, 4),
                    heuristic_score=round(heuristic, 4),
                )
            )

        # Sort descending by total heuristic score
        scored_results.sort(key=lambda item: item.heuristic_score, reverse=True)
        return scored_results[:top_k]


if __name__ == "__main__":
    all_chunks = load_and_chunk_corpus()
    retriever = HeuristicEvidenceRetriever(all_chunks)

    test_query = "What percentage of renewable generation did solar power reach in 2026?"
    results = retriever.search(test_query, top_k=3)

    print(f"Query: {test_query}\n")
    for rank, res in enumerate(results, start=1):
        print(
            f"Rank #{rank} | Heuristic Score: {res.heuristic_score} "
            f"(Sim: {res.semantic_similarity}, KW: {res.keyword_overlap}, Trust: {res.chunk.reliability_weight})"
        )
        print(f"Source: [{res.chunk.chunk_id}] -> {res.chunk.text}\n")