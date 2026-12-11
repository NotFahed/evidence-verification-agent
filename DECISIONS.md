# DECISIONS.md — Architectural & Engineering Decisions

## 1. Hybrid TF-IDF + FAISS Index over Heavy Transformer Embeddings
- **Decision:** Used `scikit-learn` TF-IDF (`ngram_range=(1, 2)`) normalized with L2 norms inside a `faiss.IndexFlatIP` vector index instead of large neural embedding models.
- **Why:** Guarantees 100% offline execution, sub-15ms latency on standard 8GB RAM laptops, and deterministic reproducibility during live viva demonstrations without external API failures.
- **Trade-off:** Exact lexical and bigram matching is prioritized over deep synonym paraphrasing; mitigated via multi-factor heuristic re-ranking.

## 2. Custom Multi-Factor Heuristic Search Function (`src/search.py`)
- **Decision:** Combined cosine similarity (`0.50`), query keyword overlap (`0.30`), and source reliability weight (`0.20`) into an explicit heuristic scoring formula.
- **Why:** Pure similarity search treats unverified blogs equally with official reports. Incorporating source reliability ensures authoritative evidence ranks first when conflicting sources exist.
- **Trade-off:** Requires domain-calibrated weights (`0.50 / 0.30 / 0.20`) that may need tuning for new document genres.

## 3. Authoritative Source Precedence & Logic Rules (`src/verifier.py`)
- **Decision:** Implemented explicit Python logic rules for minimum confidence thresholds, authoritative source precedence (`reliability_weight`), numerical/percentage consistency checks (excluding 4-digit calendar years), and negation/antonym conflict detection.
- **Why:** Prevents LLM hallucinations, ensures unverified blogs cannot override official reports when a false claim mimics blog wording, and provides transparent rule-level explanations (`applied_rule`) for every verdict.
- **Trade-off:** Complex rhetorical sarcasm or multi-hop implicit inference across distant paragraphs is less flexible than a full neural NLI model.

## 4. Rule-Based Compound Query Decomposer (`src/agent.py`)
- **Decision:** Used regex-driven clause boundary detection (splitting on semicolons, sentence boundaries, and interrogative conjunctions) inside the PEAS agent's `act()` loop.
- **Why:** Allows multi-part questions to retrieve distinct citations per sub-claim rather than averaging embeddings across unrelated topics.