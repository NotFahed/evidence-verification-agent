# FLOW.md — System Architecture & Data Pipeline

## End-to-End Workflow
1. **Input & Corpus Ingestion (`src/ingest.py`)**
   - Reads approved `.txt` and `.pdf` files from `data/corpus/`.
   - Splits documents into overlapping chunks and assigns unique IDs (`source_name#chunk_id`).
2. **Query Decomposition (`src/agent.py` — PEAS Agent)**
   - Breaks a complex user research question into atomic sub-queries.
3. **Heuristic Evidence Retrieval (`src/search.py`)**
   - Encodes chunks into dense/sparse vectors indexed in `FAISS`.
   - Applies a custom heuristic score combining cosine similarity, exact keyword overlap, and source reliability weight.
4. **Logic & Rule-Based Verification (`src/verifier.py`)**
   - Evaluates candidate claims against retrieved evidence chunks using explicit entailment, negation/contradiction, and confidence threshold rules.
   - Classifies each sub-claim into `SUPPORTED`, `CONTRADICTED`, or `INSUFFICIENT_EVIDENCE`.
5. **Cited Report Generation (`main.py`)**
   - Outputs a structured verification report with inline citations, confidence scores, and uncertainty warnings.