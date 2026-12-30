# CONTRIBUTING.md — Team Roles & Contributions

## Team Structure & Contribution Summary

Primary system architecture, end-to-end development, testing, CI workflow, documentation, and all repository commits to date have been authored by **Fahad Shahbaz (`F2024376275`, `@NotFahed`)**. Supporting roles accurately reflect non-commit verification, review, and logistics work alongside the finalized codebase.

| Team Member | Role | Repository Status | Contributions & Responsibilities |
| :--- | :--- | :--- | :--- |
| **Fahad Shahbaz** (`F2024376275`, `@NotFahed`) | Team Lead & Primary Developer | All repository commits to date | End-to-end design and implementation of `src/ingest.py`, `src/search.py`, `src/verifier.py`, `src/agent.py`, `src/baseline.py`, `src/evaluate.py`, `main.py`, `app.py` (Streamlit UI), `data/corpus/`, `data/test_queries.json`, `tests/`, `evaluation_results.json`, `evaluation_chart.png`, `.github/workflows`, and all project documentation. |
| **Faheem Shahbaz** (`F2024376276`) | Data Quality, Testing & Evaluation Support | Review & QA support (no direct commits recorded yet) | Assisted in reviewing approved source files in `data/corpus/`, manual edge-case testing on PDF/TXT uploads (contradictions and unsupported claims), cross-checking benchmark figures across `data/test_queries.json`, `evaluation_results.json`, and `evaluation_chart.png`, smoke-testing the Streamlit Cloud deployment, and preparing for the live demonstration. |
| **Mubashir Akbar** (`F2024376298`) | Documentation & Logistics Support | No commits recorded | Assisted with documentation proofreading and final submission/recording logistics. |

> **Transparency Note:** Per course guidelines requiring that all documented claims align with verified repository evidence, GitHub commit history strictly reflects authored code commits to date. If additional commits are pushed by any member before final submission, this table will be updated accordingly.

## Git Commit & Branch Conventions

1. Keep `main` always runnable with all pytest checks passing (`py -m pytest -v`).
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
