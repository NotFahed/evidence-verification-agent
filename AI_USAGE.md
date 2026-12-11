# AI_USAGE.md — AI-Assisted Development Log & Reflection

## 1. AI Development Tools Used
- **Primary AI Collaborator:** Google Gemini (used for system architecture planning, PEAS agent design, heuristic formula refinement, and test suite generation).
- **IDE Environment:** Visual Studio Code with integrated PowerShell terminal workflows for incremental implementation, `pytest` validation, and debugging.

## 2. Representative Prompts & Workflows
1. **Architecture & Course Alignment:** *"Design an offline-first Evidence-Grounded Research & Verification Agent mapping PEAS, Heuristic Search, and Logic Representation without relying on external LLM wrappers."*
2. **Heuristic Scoring Design:** *"Create a FAISS-backed retriever that combines cosine similarity, keyword overlap, and source reliability weights to prioritize official reports over unverified blogs."*
3. **Evaluation Benchmark:** *"Generate a 12-query benchmark suite testing single facts, multi-part questions, numerical contradictions, negation conflicts, and out-of-corpus unanswerable queries against a single-pass baseline."*

## 3. Challenges Encountered & Manual Corrections
- **Authoritative Precedence Bug:** During `pytest` execution, a false claim mimicking blog phrasing (`18%`) initially ranked the unverified blog above the official report (`42%`). Fixed `LogicClaimVerifier.verify()` in `src/verifier.py` to select the highest-reliability valid candidate above threshold as ground truth.
- **Calendar Year False Contradictions:** Initial quantity-extraction regex treated 4-digit years (`2026`) as conflicting numerical metrics against percentages (`42%`). Updated `extract_quantities()` to filter out `20\d{2}` year tokens.
- **Compound Query Splitting:** Refined the regex in `src/agent.py` to split on `"and"` only when followed by an interrogative or auxiliary verb (`what`, `how`, `is`, `does`, etc.) so compound nouns remain intact.

## 4. Verification of AI-Generated Code
- Every module was independently executed via CLI entry points, validated with 6 automated unit tests (`py -m pytest -v`), and benchmarked against `src/baseline.py` to confirm 0% hallucination on out-of-corpus queries.