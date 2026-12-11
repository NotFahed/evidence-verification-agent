# Evidence-Grounded Research & Verification Agent

An AI-powered verification agent built for the **Complex Computing Problem (CCP)** in *Introduction to Artificial Intelligence* (5th Semester, UMT).

## Core AI Concepts Mapped
1. **Agents & Environments (PEAS):** Autonomous research agent decomposing queries, sensing corpus evidence, and generating cited reports.
2. **Heuristic Search:** Custom multi-factor scoring function over a `FAISS` vector index to rank optimal evidence passages.
3. **Logic & Knowledge Representation:** Deterministic verification rules detecting support, contradiction, and insufficient evidence.

## Quick Setup
```bash
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt