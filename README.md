# Evidence-Grounded Research & Verification Agent 
[![CI](https://github.com/NotFahed/evidence-verification-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/NotFahed/evidence-verification-agent/actions/workflows/ci.yml)

An offline-capable & API-free first AI verification system developed for the **Complex Computing Problem (CCP)** in *Introduction to Artificial Intelligence* 
## Problem Overview
Standard retrieval pipelines frequently hallucinate answers on unanswerable queries, fail to decompose multi-part research questions, and treat unverified blogs equally with official reports. This agent solves all three issues using **PEAS Agent Architecture**, **Multi-Factor Heuristic Search**, and **Deterministic Logic Verification Rules**.

## Core AI Concepts Mapped
1. **Agents & Environments (PEAS — `src/agent.py`):**
   - **Performance Measure:** 100% citation accuracy, 0% hallucination rate, accurate contradiction detection.
   - **Environment:** Static, partially observable local document corpus (`data/corpus/`) with varying source reliability.
   - **Actuators:** Compound query decomposer, structured verdicts (`FULLY_SUPPORTED`, `CONTAINS_CONTRADICTIONS`, `INSUFFICIENT_EVIDENCE`), inline `[file#chunk]` citations, and conflict warnings.
   - **Sensors:** User query parser and `FAISS`-backed `HeuristicEvidenceRetriever`.
2. **Heuristic Search (`src/search.py`):**
   - Indexes L2-normalized TF-IDF vectors in `faiss.IndexFlatIP` and re-ranks candidates using:
     `h(q, c) = 0.50 * Semantic_Similarity + 0.30 * Keyword_Overlap + 0.20 * Source_Reliability`
3. **Logic & Knowledge Representation (`src/verifier.py`):**
   - Enforces minimum evidence confidence thresholds, authoritative source precedence, numerical/percentage contradiction checks, and negation/antonym conflict rules.
## Execution Modes (Offline-Capable & API-Free)
- **Zero External LLM APIs:** All PDF parsing, FAISS retrieval, and deterministic logic verification run locally inside the app without calling OpenAI, Gemini, or any external AI API.
- **Local Mode (Offline):** Runs completely offline on `http://127.0.0.1:8502` once dependencies are installed.
- **Cloud Demo (Online Access Only):** Deployed on Streamlit Community Cloud so reviewers can open it in a browser without local setup; internet is only needed to access the hosted webpage, not for external AI inference.
## Evaluation Results (12-Query Benchmark)

| Metric | Single-Pass Baseline | Verification Agent (Ours) |
| :--- | :---: | :---: |
| **Verdict Accuracy (%)** | 66.7% | **100.0%** |
| **Evidence Coverage (%)** | 75.0% | **100.0%** |
| **Hallucination Rate (%)** | 100.0% | **0.0%** |

![Evaluation Chart](evaluation_chart.png)

## Quick Start & Commands

```powershell
# 1. Create & activate virtual environment
py -m venv venv
.\venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run interactive Research & Verification CLI
py main.py

# 4. Run Baseline vs. Agent benchmark & regenerate chart
py src/evaluate.py

# 5. Run automated unit tests
py -m pytest -v
## Screenshots
| Dark Mode | Light Mode (Bulb ON) |
| :---: | :---: |
| ![Dark Mode](assets/Dark%20mode.PNG) | ![Light Mode](assets/lightmode.PNG) |

| Contradiction Detected | Insufficient Evidence |
| :---: | :---: |
| ![Contradiction](assets/contradiction.PNG) | ![Insufficient](assets/nuclear%20fusion.png) |

## QA Testing
See [TESTING.md](TESTING.md) for the full 10-case manual verification checklist covering edge cases, citations, theme contrast, benchmark metrics, and report export.

## Team & Contributions
| Member | Student ID | Contributions |
| :--- | :--- | :--- |
| *Fahad Shahbaz* | F2024376275 | Verification agent pipeline, FAISS retrieval, Streamlit UI, hanging-bulb Dark/Light toggle, deployment |
| *Faheem Shahbaz* | F2024376276 | QA & edge-case testing (TESTING.md), UI screenshots, README.md documentation, demo walkthrough |
