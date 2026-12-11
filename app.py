import json
import re
from pathlib import Path
from typing import List
import streamlit as st
from pypdf import PdfReader

from src.agent import ResearchVerificationAgent
from src.ingest import DocumentChunk, get_source_reliability, load_and_chunk_corpus
from src.verifier import VerdictStatus

st.set_page_config(
    page_title="Evidence-Grounded Verification Agent",
    page_icon="🔍",
    layout="wide",
)


def chunks_from_custom_inputs(uploaded_files, pasted_text: str, custom_source_type: str) -> List[DocumentChunk]:
    """Converts uploaded .txt/.pdf files and pasted text into DocumentChunks."""
    chunks: List[DocumentChunk] = []

    # 1. Process pasted raw text if provided
    if pasted_text.strip():
        trust = 1.0 if custom_source_type == "Official / Verified Source (Trust 1.0)" else 0.6
        paragraphs = [
            re.sub(r"\s+", " ", p).strip()
            for p in pasted_text.split("\n\n")
            if p.strip()
        ]
        for idx, para in enumerate(paragraphs):
            chunks.append(
                DocumentChunk(
                    chunk_id=f"pasted_notes.txt#chunk_{idx}",
                    source_file="pasted_notes.txt",
                    text=para,
                    reliability_weight=trust,
                )
            )

    # 2. Process uploaded .txt and .pdf files
    if uploaded_files:
        for file in uploaded_files:
            raw_text = ""
            if file.name.lower().endswith(".txt"):
                raw_text = file.read().decode("utf-8", errors="ignore")
            elif file.name.lower().endswith(".pdf"):
                reader = PdfReader(file)
                raw_text = "\n\n".join(page.extract_text() or "" for page in reader.pages)

            paragraphs = [
                re.sub(r"\s+", " ", p).strip()
                for p in raw_text.split("\n\n")
                if p.strip()
            ]
            reliability = get_source_reliability(file.name)
            for idx, para in enumerate(paragraphs):
                chunks.append(
                    DocumentChunk(
                        chunk_id=f"{file.name}#chunk_{idx}",
                        source_file=file.name,
                        text=para,
                        reliability_weight=reliability,
                    )
                )

    return chunks


# --- HEADER ---
st.title("🔍 Evidence-Grounded Research & Verification Agent")
st.caption("Offline PEAS Autonomous Agent • FAISS + Heuristic Search • Deterministic Logic Verification")

# --- SIDEBAR: KNOWLEDGE BASE SOURCE ---
with st.sidebar:
    st.header("📂 Knowledge Base Source")
    data_mode = st.radio(
        "Select Evidence Source:",
        ["Upload / Paste My Own Data", "Default Corpus (data/corpus/)"],
    )

    active_chunks: List[DocumentChunk] = []

    if data_mode == "Upload / Paste My Own Data":
        uploaded_files = st.file_uploader(
            "Upload .txt or .pdf files",
            type=["txt", "pdf"],
            accept_multiple_files=True,
            help="Tip: Prefix official files with 'official_' or 'study_' for 1.0 trust weight.",
        )
        pasted_text = st.text_area(
            "Or paste your text/notes here:",
            height=180,
            placeholder="Paste paragraphs here (separate different facts with a blank line)...",
        )
        source_type = st.selectbox(
            "Pasted Text Reliability:",
            ["Official / Verified Source (Trust 1.0)", "Unverified Blog / Forum (Trust 0.6)"],
        )
        active_chunks = chunks_from_custom_inputs(uploaded_files, pasted_text, source_type)
    else:
        active_chunks = load_and_chunk_corpus("data/corpus")

    st.divider()
    st.metric("Indexed Evidence Chunks", len(active_chunks))

    if active_chunks:
        with st.expander("View Indexed Chunks & Citations"):
            for c in active_chunks:
                st.markdown(f"**`[{c.chunk_id}]`** *(Trust: {c.reliability_weight})*")
                st.write(c.text)
                st.markdown("---")

# --- MAIN TABS ---
tab_verify, tab_eval = st.tabs(["🧪 Live Research & Verification", "📊 Baseline Benchmark & Metrics"])

with tab_verify:
    if not active_chunks:
        st.info("👈 Left sidebar me apna text paste karein ya koi `.txt` / `.pdf` file upload karein, phir neeche sawal poochein.")
    else:
        agent = ResearchVerificationAgent(active_chunks)

        # Quick sample prompts when using default corpus
        if data_mode == "Default Corpus (data/corpus/)":
            st.markdown("**Quick Viva Demo Queries:**")
            col1, col2, col3 = st.columns(3)
            if col1.button("Compound Query (Multi-Part)"):
                st.session_state["query_input"] = (
                    "What percentage of renewable generation did solar power reach in 2026, "
                    "and how much do HVDC transmission lines reduce power losses?"
                )
            if col2.button("False Claim (Contradiction)"):
                st.session_state["query_input"] = (
                    "Solar power capacity only reached 18% of total renewable generation in 2026."
                )
            if col3.button("Out-of-Corpus (Anti-Hallucination)"):
                st.session_state["query_input"] = (
                    "What is the nuclear fusion reactor power output in Antarctica?"
                )

        query = st.text_input(
            "Enter a research question or factual claim to verify:",
            value=st.session_state.get("query_input", ""),
            placeholder="e.g., What are the key requirements mentioned in my uploaded document?",
        )

        if st.button("Verify with Agent", type="primary") and query.strip():
            report = agent.act(query.strip())

            # Overall Verdict Banner
            if report.overall_status == "FULLY_SUPPORTED":
                st.success(f"**OVERALL VERDICT: {report.overall_status}**  |  Latency: {report.latency_ms} ms")
            elif report.overall_status == "CONTAINS_CONTRADICTIONS":
                st.error(f"**OVERALL VERDICT: {report.overall_status}**  |  Latency: {report.latency_ms} ms")
            elif report.overall_status == "PARTIALLY_SUPPORTED":
                st.warning(f"**OVERALL VERDICT: {report.overall_status}**  |  Latency: {report.latency_ms} ms")
            else:
                st.info(f"**OVERALL VERDICT: {report.overall_status}**  |  Latency: {report.latency_ms} ms")

            # Sub-query breakdown
            st.subheader(f"Decomposed Sub-Queries ({len(report.sub_queries)})")
            for idx, v in enumerate(report.verifications, start=1):
                with st.container(border=True):
                    st.markdown(f"**Sub-Query #{idx}:** {v.query}")
                    c1, c2, c3 = st.columns(3)
                    c1.markdown(f"**Status:** `{v.status.value}`")
                    c2.markdown(f"**Logic Rule:** `{v.applied_rule}`")
                    c3.markdown(f"**Heuristic Score:** `{v.confidence_score}`")

                    st.write(f"**Finding:** {v.verified_answer}")
                    if v.uncertainty_flags:
                        for flag in v.uncertainty_flags:
                            st.warning(f"⚠️ {flag}")

            cite_text = ", ".join(f"`{c}`" for c in report.all_citations) if report.all_citations else "None"
            st.markdown(f"**Verified Citations:** {cite_text}")

with tab_eval:
    st.subheader("Single-Pass Baseline vs. Verification Agent (12-Query Benchmark)")
    results_path = Path("evaluation_results.json")
    chart_path = Path("evaluation_chart.png")

    if results_path.exists():
        metrics = json.loads(results_path.read_text(encoding="utf-8"))
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("### Single-Pass Baseline")
            st.json(metrics.get("Single-Pass Baseline", {}))
        with col_b:
            st.markdown("### Verification Agent (Ours)")
            st.json(metrics.get("Verification Agent (Ours)", {}))

    if chart_path.exists():
        st.image(str(chart_path), caption="Automated Benchmark Comparison", use_container_width=True)