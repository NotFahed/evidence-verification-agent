# CONTRIBUTING.md — Team Roles & Development Workflow

## Team Structure & Module Ownership
- **Fahad Shahbaz (Team Lead — Core AI Engine):** Designed and implemented `src/search.py` (FAISS + Heuristic Search), `src/verifier.py` (Deterministic Logic Rules & Precedence), `src/agent.py` (PEAS Agent & Query Decomposer), and `main.py`.
- **Team Member 2 (Data & Ingestion Pipeline):** Curated approved source documents in `data/corpus/`, implemented `src/ingest.py` with Pydantic chunk schemas and source reliability weights, and added unit tests in `tests/`.
- **Team Member 3 (Benchmarking & Evaluation):** Built the 12-case evaluation dataset (`data/test_queries.json`), implemented the `src/baseline.py` single-pass retriever, and created `src/evaluate.py` for automated metric charts.

## Git Commit & Branch Conventions
1. Keep `main` always runnable with all `pytest` checks passing (`py -m pytest -v`).
2. Use structured commit prefixes:
   - `feat(module):` for new features
   - `fix(module):` for bug fixes and rule refinements
   - `test(module):` for unit and integration tests
   - `docs:` for architecture, reflection, and usage documentation
3. Never commit `venv/`, `__pycache__/`, or API secrets.

## Adding New Knowledge Sources
1. Place approved `.txt` or `.pdf` files inside `data/corpus/`.
2. Separate self-contained factual paragraphs with a blank line (`\n\n`).
3. Prefix official/peer-reviewed filenames with `official_` or `study_` to assign `1.0` reliability weight.