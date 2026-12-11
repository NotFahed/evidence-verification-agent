# AGENTS.md — AI Engineering & Development Guidelines

## Project Overview
**Evidence-Grounded Research & Verification Agent (A04)**
An offline-first intelligent verification system that decomposes user queries, retrieves relevant passages using FAISS + custom Heuristic Search, and applies deterministic Logic Rules to verify claims against approved sources without hallucination.

## Repository Structure
- `data/corpus/` — Approved source documents (`.txt`, `.pdf`)
- `data/test_queries.json` — Evaluation dataset (supported, contradicted, and unanswerable queries)
- `src/ingest.py` — Document loading, cleaning, and chunking with metadata
- `src/search.py` — TF-IDF/FAISS vector indexing and custom Heuristic Search scorer
- `src/verifier.py` — Explicit Logic & Knowledge Representation rules for claim verification
- `src/agent.py` — PEAS Agent workflow (Decompose -> Retrieve -> Verify -> Report)
- `src/baseline.py` — Single-pass retrieval baseline for performance comparison
- `src/evaluate.py` — Automated metrics runner (Citation Accuracy, Hallucination Rate, Latency)
- `tests/` — Pytest unit tests for verification logic and edge cases

## Engineering Rules
1. Never rely solely on an LLM API; core reasoning must reside in Python search and logic modules.
2. Every verified claim must include an exact `[doc_id:chunk_id]` citation.
3. Unsupported or contradictory claims must be explicitly flagged rather than guessed.
4. Keep modules small, readable, and deterministic for live viva inspection.