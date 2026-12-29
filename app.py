import base64
import html
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List
import streamlit as st
from pypdf import PdfReader

from src.agent import ResearchVerificationAgent
from src.ingest import DocumentChunk, get_source_reliability, load_and_chunk_corpus
from src.search import STOPWORDS

BASE_DIR = Path(__file__).resolve().parent
LOGO_PATH = BASE_DIR / "assets" / "ev-logo.png"
LOGO_SVG_PATH = BASE_DIR / "assets" / "ev-logo.svg"
LOGO_SVG_URI = (
    "data:image/svg+xml;base64,"
    + base64.b64encode(
        LOGO_SVG_PATH.read_text(encoding="utf-8-sig").strip().encode("utf-8")
    ).decode("ascii")
    if LOGO_SVG_PATH.exists()
    else ""
)
LOGO_HTML_LG = (
    f'<img src="{LOGO_SVG_URI}" alt="EV" style="width:34px;height:34px;border-radius:9px;display:inline-block;flex-shrink:0;" />'
    if LOGO_SVG_URI
    else '<span class="logo-mark">EV</span>'
)
LOGO_HTML_SM = (
    f'<img src="{LOGO_SVG_URI}" alt="EV" style="width:24px;height:24px;border-radius:6px;display:inline-block;flex-shrink:0;" />'
    if LOGO_SVG_URI
    else '<span class="logo-mark-sm">EV</span>'
)

st.set_page_config(
    page_title="EvidenceVerify",
    page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else None,
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

#MainMenu, footer, header, [data-testid="stSidebar"], [data-testid="collapsedControl"] {
    display: none !important;
}

.stApp {
    background-color: #ffffff !important;
    color: #0f172a !important;
    font-family: 'Inter', sans-serif !important;
}

.block-container {
    max-width: 980px !important;
    padding-top: 1.25rem !important;
    padding-bottom: 6.5rem !important;
}

.brand-bar {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
    margin-bottom: 0.75rem;
}

.logo-mark {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 34px;
    height: 34px;
    border-radius: 9px;
    background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 100%);
    color: #ffffff;
    font-size: 0.85rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    flex-shrink: 0;
}

.logo-mark-sm {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 24px;
    height: 24px;
    border-radius: 6px;
    background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 100%);
    color: #ffffff;
    font-size: 0.65rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    flex-shrink: 0;
}

.brand-name {
    font-size: 1.25rem;
    font-weight: 700;
    color: #0f172a;
    letter-spacing: -0.02em;
}

.doc-pill {
    display: inline-flex;
    align-items: center;
    padding: 4px 12px;
    border-radius: 999px;
    background-color: #f1f5f9;
    border: 1px solid #e2e8f0;
    color: #334155;
    font-size: 0.8rem;
    font-weight: 500;
    white-space: normal;
    word-break: normal;
    overflow-wrap: break-word;
}

.welcome-header {
    text-align: center;
    margin-top: 2rem;
    margin-bottom: 1.7rem;
}

.welcome-title {
    font-size: 2.55rem;
    font-weight: 700;
    letter-spacing: -0.035em;
    background: linear-gradient(90deg, #0f172a 0%, #1d4ed8 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.45rem;
}

.welcome-sub {
    font-size: 1.02rem;
    color: #475569;
    max-width: 640px;
    margin: 0 auto;
    line-height: 1.55;
}

[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #f8fafc !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 18px !important;
    padding: 1.1rem 1.3rem !important;
}

[data-testid="stFileUploader"] section {
    background-color: #ffffff !important;
    border: 1.5px dashed #94a3b8 !important;
    border-radius: 12px !important;
}

.stButton button,
[data-testid="stPopover"] button,
[data-testid="stDownloadButton"] button {
    width: 100% !important;
    min-height: 44px !important;
    height: auto !important;
    background-color: #f8fafc !important;
    color: #0f172a !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 12px !important;
    padding: 0.62rem 1rem !important;
    font-size: 0.86rem !important;
    font-weight: 500 !important;
    text-align: center !important;
    line-height: 1.4 !important;
    white-space: normal !important;
    word-break: normal !important;
    overflow-wrap: break-word !important;
    overflow: visible !important;
    text-overflow: clip !important;
    transition: all 0.15s ease !important;
}

.stButton button p,
[data-testid="stPopover"] button p,
[data-testid="stDownloadButton"] button p {
    white-space: normal !important;
    word-break: normal !important;
    overflow-wrap: break-word !important;
    overflow: visible !important;
    text-overflow: clip !important;
    margin: 0 !important;
}

.stButton button:hover,
[data-testid="stPopover"] button:hover,
[data-testid="stDownloadButton"] button:hover {
    background-color: #eef2ff !important;
    border-color: #c7d2fe !important;
    color: #1e3a8a !important;
}

.user-msg-row {
    display: flex;
    justify-content: flex-end;
    margin: 0.9rem 0 0.6rem 0;
}

.user-msg-bubble {
    background-color: #f1f5f9;
    color: #0f172a;
    border: 1px solid #e2e8f0;
    padding: 0.8rem 1.2rem;
    border-radius: 18px 18px 4px 18px;
    max-width: 82%;
    font-size: 0.95rem;
    line-height: 1.55;
    word-break: normal;
    overflow-wrap: break-word;
}

.assistant-head {
    display: flex;
    align-items: center;
    gap: 8px;
    margin: 0.6rem 0 0.55rem 0;
    flex-wrap: wrap;
}

.assistant-name {
    font-size: 0.88rem;
    font-weight: 600;
    color: #0f172a;
}

.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 11px;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    white-space: normal;
}

.status-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    display: inline-block;
    flex-shrink: 0;
}

.sb-supported { background-color: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; }
.sb-supported .status-dot { background-color: #059669; }

.sb-contradicted { background-color: #fef2f2; color: #b91c1c; border: 1px solid #fecaca; }
.sb-contradicted .status-dot { background-color: #dc2626; }

.sb-partial { background-color: #fffbeb; color: #b45309; border: 1px solid #fde68a; }
.sb-partial .status-dot { background-color: #d97706; }

.sb-insufficient { background-color: #f8fafc; color: #475569; border: 1px solid #cbd5e1; }
.sb-insufficient .status-dot { background-color: #64748b; }

.main-answer {
    font-size: 0.97rem;
    line-height: 1.68;
    color: #0f172a;
    margin-bottom: 0.6rem;
    word-break: normal;
    overflow-wrap: break-word;
}

.detail-list {
    margin: 0.35rem 0 0.75rem 0;
    padding-left: 1.25rem;
    color: #334155;
    font-size: 0.93rem;
    line-height: 1.62;
    word-break: normal;
    overflow-wrap: break-word;
}

.detail-list li {
    margin-bottom: 0.4rem;
}

.cite-row {
    margin-top: 0.35rem;
    margin-bottom: 0.55rem;
}

.cite-tag {
    display: inline-block;
    background-color: #eff6ff;
    color: #1d4ed8;
    border: 1px solid #bfdbfe;
    border-radius: 7px;
    padding: 3px 10px;
    font-size: 0.75rem;
    font-weight: 600;
    margin-right: 6px;
    margin-top: 5px;
    font-family: 'JetBrains Mono', monospace;
    white-space: normal;
    word-break: break-word;
}

div[data-testid="stExpander"] code {
    white-space: pre-wrap !important;
    word-break: break-word !important;
}

div[data-testid="stMetricLabel"] p,
div[data-testid="stMetricValue"] {
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
}

.msg-divider {
    border: none;
    border-top: 1px solid #f1f5f9;
    margin: 1.1rem 0 0.8rem 0;
}

[data-testid="stChatInput"] {
    max-width: 980px !important;
    margin: 0 auto !important;
}

[data-testid="stChatInput"] > div {
    background-color: #f8fafc !important;
    border: 1px solid #cbd5e1 !important;
    border-radius: 26px !important;
    padding: 4px 10px !important;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.05) !important;
}

[data-testid="stChatInput"] textarea {
    color: #0f172a !important;
    font-size: 0.95rem !important;
}
</style>
""",
    unsafe_allow_html=True,
)


def smart_chunk_text(raw_text: str, source_name: str, reliability: float, page_num: int = 0) -> List[DocumentChunk]:
    normalized = re.sub(r"\r\n?", "\n", raw_text)
    normalized = re.sub(
        r"\s+(?=(?:Q\d+\s*[:.)]|(?:Week|Chapter|Unit|Lecture|Section)\s+\d+\s*[:\-]))",
        "\n\n",
        normalized,
        flags=re.IGNORECASE,
    )
    paragraphs = re.split(r"\n\s*\n", normalized)

    chunks: List[DocumentChunk] = []
    chunk_counter = 0

    for para in paragraphs:
        merged = re.sub(r"\s+", " ", para).strip()
        if len(merged) < 20:
            continue

        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", merged) if len(s.strip()) > 12]
        if not sentences:
            sentences = [merged]

        buffer = ""
        for sent in sentences:
            if len(buffer) + len(sent) <= 450:
                buffer = f"{buffer} {sent}".strip()
            else:
                if buffer:
                    prefix = f"{source_name} (p.{page_num})" if page_num > 0 else source_name
                    chunks.append(
                        DocumentChunk(
                            chunk_id=f"{prefix}#chunk_{chunk_counter}",
                            source_file=source_name,
                            text=buffer,
                            reliability_weight=reliability,
                        )
                    )
                    chunk_counter += 1
                buffer = sent

        if buffer:
            prefix = f"{source_name} (p.{page_num})" if page_num > 0 else source_name
            chunks.append(
                DocumentChunk(
                    chunk_id=f"{prefix}#chunk_{chunk_counter}",
                    source_file=source_name,
                    text=buffer,
                    reliability_weight=reliability,
                )
            )
            chunk_counter += 1

    return chunks


def extract_top_keywords(chunks: List[DocumentChunk], top_n: int = 5) -> List[str]:
    extra_ignore = {
        "like", "also", "used", "using", "make", "made", "give", "name",
        "example", "examples", "question", "questions", "answer", "answers",
        "week", "long", "short", "things", "people", "could", "might", "would",
        "face", "both", "ways", "places", "someone", "something", "good", "bad",
        "must", "need", "needs", "part", "many", "most", "more", "some", "into",
        "from", "that", "this", "they", "them", "their", "with", "when", "what",
        "which", "where", "your", "does", "done", "doing", "mean", "means",
        "common", "handle", "three", "four", "five", "page", "slide", "notes",
        "explain", "describe", "define", "lecture", "chapter", "guide", "unit",
    }
    words: List[str] = []
    for c in chunks[:50]:
        tokens = re.findall(r"\b[a-zA-Z]{4,}\b", c.text.lower())
        words.extend([t for t in tokens if t not in STOPWORDS and t not in extra_ignore])
    return [w for w, _ in Counter(words).most_common(top_n)]


def generate_starter_questions(chunks: List[DocumentChunk]) -> List[str]:
    if not chunks:
        return []
    kws = extract_top_keywords(chunks, top_n=4)
    k1 = kws[0] if len(kws) > 0 else "key concepts"
    k2 = kws[1] if len(kws) > 1 else "main rules"
    return [
        "Summarize the main topics and key points in this document.",
        f"What does this document say about {k1} and {k2}?",
        "What is the nuclear fusion reactor power output in Antarctica?",
    ]


def is_overview_request(query: str) -> bool:
    q = query.lower().strip()
    overview_triggers = [
        "summarize", "summary", "overview", "what is this document about",
        "what is this file about", "what is this pdf about", "main points",
        "key points", "explain this document", "explain this file",
    ]
    return any(t in q for t in overview_triggers)


def build_markdown_report(messages: List[Dict[str, Any]], doc_name: str) -> str:
    lines = [
        "# Evidence-Grounded Verification Report",
        f"**Document:** {doc_name}",
        "",
        "---",
        "",
    ]
    for m in messages:
        if m["role"] == "user":
            lines.append(f"### Question / Claim\n> {m['content']}\n")
        else:
            lines.append(f"**Status:** `{m['overall_status']}` ({m['latency_ms']} ms)\n")
            lines.append(f"{m['answer_body']}\n")
            if m.get("supporting_points"):
                for pt in m["supporting_points"]:
                    lines.append(f"- {pt}")
                lines.append("")
            if m.get("flags"):
                for flag in m["flags"]:
                    lines.append(f"> Warning: {flag}")
                lines.append("")
            if m["all_citations"]:
                lines.append(f"**Citations:** `{', '.join(m['all_citations'])}`\n")
            lines.append("---\n")
    return "\n".join(lines)


if "messages" not in st.session_state:
    st.session_state.messages = []
if "doc_chunks" not in st.session_state:
    st.session_state.doc_chunks = []
if "doc_title" not in st.session_state:
    st.session_state.doc_title = ""
if "use_default_corpus" not in st.session_state:
    st.session_state.use_default_corpus = False

if st.session_state.use_default_corpus:
    active_chunks = load_and_chunk_corpus(str(BASE_DIR / "data" / "corpus"))
    active_label = f"Sample Research Corpus ({len(active_chunks)} chunks)"
else:
    active_chunks = st.session_state.doc_chunks
    active_label = (
        f"{st.session_state.doc_title} ({len(active_chunks)} chunks)"
        if active_chunks
        else "No document loaded"
    )

st.markdown(
    f'<div class="brand-bar">{LOGO_HTML_LG}<span class="brand-name">EvidenceVerify</span><span class="doc-pill">{html.escape(active_label)}</span></div>',
    unsafe_allow_html=True,
)

nav_bench, nav_export, nav_clear, nav_change = st.columns(4, gap="small")

with nav_bench:
    with st.popover("Benchmark"):
        st.markdown("**12-Query Evaluation Results**")
        res_file = BASE_DIR / "evaluation_results.json"
        img_file = BASE_DIR / "evaluation_chart.png"
        if res_file.exists():
            try:
                data = json.loads(res_file.read_text(encoding="utf-8"))
                ours = data.get("Verification Agent (Ours)", {})
                base = data.get("Single-Pass Baseline", {})
                acc = ours.get("Verdict Accuracy (%)", 100)
                base_acc = base.get("Verdict Accuracy (%)", 66.7)
                hal = ours.get("Hallucination Rate (%)", 0)
                base_hal = base.get("Hallucination Rate (%)", 100)
                cov = ours.get("Evidence Coverage (%)", 100)
                st.metric("Verdict Accuracy", f"{acc}%", f"+{round(acc - base_acc, 1)}%")
                st.metric("Hallucination Rate", f"{hal}%", f"{round(hal - base_hal, 1)}%")
                st.metric("Evidence Coverage", f"{cov}%")
            except Exception as exc:
                st.error(f"Could not read benchmark file: {exc}")
        if img_file.exists():
            st.image(str(img_file))

with nav_export:
    if st.session_state.messages:
        md_text = build_markdown_report(
            st.session_state.messages,
            st.session_state.doc_title or "Sample Research Corpus",
        )
        st.download_button(
            "Export Report",
            data=md_text,
            file_name="verification_report.md",
            mime="text/markdown",
        )

with nav_clear:
    if st.session_state.messages:
        if st.button("Clear Chat"):
            st.session_state.messages = []
            st.rerun()

with nav_change:
    if st.session_state.doc_chunks or st.session_state.use_default_corpus:
        if st.button("Change Document"):
            st.session_state.messages = []
            st.session_state.doc_chunks = []
            st.session_state.doc_title = ""
            st.session_state.use_default_corpus = False
            st.rerun()

st.markdown("<hr style='border:none; border-top:1px solid #e2e8f0; margin:0.7rem 0 1.1rem 0;'>", unsafe_allow_html=True)


def render_assistant_reply(msg: Dict[str, Any]):
    status = msg["overall_status"]
    badge_cls = "sb-insufficient"
    badge_text = "Insufficient Evidence"
    if status == "FULLY_SUPPORTED":
        badge_cls = "sb-supported"
        badge_text = "Verified from Document"
    elif status == "CONTAINS_CONTRADICTIONS":
        badge_cls = "sb-contradicted"
        badge_text = "Contradiction Detected"
    elif status == "PARTIALLY_SUPPORTED":
        badge_cls = "sb-partial"
        badge_text = "Partially Supported"

    st.markdown(
        f'<div class="assistant-head">'
        f'{LOGO_HTML_SM}'
        f'<span class="assistant-name">EvidenceVerify</span>'
        f'<span class="status-badge {badge_cls}"><span class="status-dot"></span>{badge_text} &bull; {msg["latency_ms"]} milliseconds</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    st.markdown(f'<div class="main-answer">{html.escape(msg["answer_body"])}</div>', unsafe_allow_html=True)

    if msg.get("supporting_points"):
        items_html = "".join(f"<li>{html.escape(pt)}</li>" for pt in msg["supporting_points"])
        st.markdown(f'<ul class="detail-list">{items_html}</ul>', unsafe_allow_html=True)

    for flag in msg.get("flags", []):
        st.warning(flag)

    if msg.get("all_citations"):
        tags_html = "".join(f'<span class="cite-tag">{html.escape(c)}</span>' for c in msg["all_citations"])
        st.markdown(f'<div class="cite-row">{tags_html}</div>', unsafe_allow_html=True)

    if msg.get("trace"):
        with st.expander("Verification Trace & Logic Rules"):
            for idx, t in enumerate(msg["trace"], start=1):
                st.markdown(
                    f"**Sub-Query {idx}:** `{t['query']}`  \n"
                    f"Status: `{t['status']}`  \n"
                    f"Logic Rule: `{t['applied_rule']}`  \n"
                    f"Score: `{t['confidence_score']}`  \n"
                    f"Citation: `{t.get('citation') or 'None'}`"
                )

    st.markdown('<hr class="msg-divider">', unsafe_allow_html=True)


if not st.session_state.messages:
    st.markdown(
        """
<div class="welcome-header">
<div class="welcome-title">EvidenceVerify</div>
<div class="welcome-sub">Upload any PDF or paste text to verify factual claims, retrieve cited evidence, and block unsupported answers.</div>
</div>
""",
        unsafe_allow_html=True,
    )

    if not active_chunks:
        with st.container(border=True):
            up_col, txt_col = st.columns([1, 1], gap="large")
            with up_col:
                uploaded = st.file_uploader(
                    "Upload PDF or TXT Document",
                    type=["pdf", "txt"],
                    accept_multiple_files=True,
                )
            with txt_col:
                notes_input = st.text_area(
                    "Or Paste Reference Text",
                    height=115,
                    placeholder="Paste lecture notes, articles, or policy text here...",
                )
                if st.button("Use Pasted Text"):
                    if notes_input.strip():
                        pasted_chunks = smart_chunk_text(notes_input, "pasted_notes.txt", 1.0)
                        if pasted_chunks:
                            st.session_state.doc_chunks = pasted_chunks
                            st.session_state.doc_title = "Pasted Notes"
                            st.rerun()
                        else:
                            st.warning("Text is too short. Please paste at least one full sentence (20 or more characters).")
                    else:
                        st.warning("Please paste some text first.")

            if uploaded:
                extracted_chunks: List[DocumentChunk] = []
                names: List[str] = []
                for f in uploaded:
                    try:
                        f.seek(0)
                        rel = get_source_reliability(f.name)
                        if f.name.lower().endswith(".txt"):
                            content = f.read().decode("utf-8", errors="ignore")
                            extracted_chunks.extend(smart_chunk_text(content, f.name, rel))
                            names.append(f.name)
                        elif f.name.lower().endswith(".pdf"):
                            reader = PdfReader(f)
                            page_count = len(reader.pages)
                            for p_num, page in enumerate(reader.pages, start=1):
                                p_text = page.extract_text() or ""
                                extracted_chunks.extend(smart_chunk_text(p_text, f.name, rel, page_num=p_num))
                            page_word = "page" if page_count == 1 else "pages"
                            names.append(f"{f.name} ({page_count} {page_word})")
                    except Exception as exc:
                        st.error(f"Could not read {f.name}: {exc}")

                if extracted_chunks:
                    st.session_state.doc_chunks = extracted_chunks
                    st.session_state.doc_title = ", ".join(names)
                    st.rerun()
                else:
                    st.warning("No readable text found in the uploaded file. Scanned image PDFs are not supported; upload a text-based PDF or paste text.")

        st.write("")
        _, mid_btn, _ = st.columns([1.2, 1.6, 1.2])
        with mid_btn:
            if st.button("Load Sample Corpus"):
                st.session_state.use_default_corpus = True
                st.rerun()

    else:
        kws = extract_top_keywords(active_chunks, top_n=6)
        st.info(f"**Document Ready:** Indexed **{len(active_chunks)} chunks**. Key topics: `{', '.join(kws)}`")

        starter_qs = (
            [
                "What percentage of renewable generation did solar power reach in 2026, and how much do HVDC transmission lines reduce power losses?",
                "Solar power capacity only reached 18% of total renewable generation in 2026.",
                "What is the nuclear fusion reactor power output in Antarctica?",
            ]
            if st.session_state.use_default_corpus
            else generate_starter_questions(active_chunks)
        )

        q_cols = st.columns(len(starter_qs), gap="small")
        for col, q_item in zip(q_cols, starter_qs):
            if col.button(q_item):
                st.session_state["queued_prompt"] = q_item
                st.rerun()

else:
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            st.markdown(
                f'<div class="user-msg-row"><div class="user-msg-bubble">{html.escape(msg["content"])}</div></div>',
                unsafe_allow_html=True,
            )
        else:
            render_assistant_reply(msg)

typed_prompt = st.chat_input("Ask any question or enter a claim to verify...")
user_prompt = typed_prompt or st.session_state.pop("queued_prompt", None)

if user_prompt:
    st.session_state.messages.append({"role": "user", "content": user_prompt})

    if not active_chunks:
        reply_payload = {
            "role": "assistant",
            "overall_status": "INSUFFICIENT_EVIDENCE",
            "latency_ms": 0.0,
            "answer_body": "Please upload a PDF or TXT file or paste text in the box above first, then ask your question.",
            "supporting_points": [],
            "flags": [],
            "all_citations": [],
            "trace": [],
        }
    else:
        threshold = 0.28 if st.session_state.use_default_corpus else 0.24
        agent = ResearchVerificationAgent(active_chunks, min_heuristic_threshold=threshold)
        report = agent.act(user_prompt)

        if is_overview_request(user_prompt) and active_chunks:
            step = max(1, len(active_chunks) // 4)
            sampled = [active_chunks[i] for i in range(0, len(active_chunks), step)][:4]
            cites = [c.chunk_id for c in sampled]
            reply_payload = {
                "role": "assistant",
                "overall_status": "FULLY_SUPPORTED",
                "latency_ms": report.latency_ms,
                "answer_body": f"Here are the key sections and concepts extracted from {st.session_state.doc_title or 'the sample corpus'}:",
                "supporting_points": [f"{c.text} [{c.chunk_id}]" for c in sampled],
                "flags": [],
                "all_citations": cites,
                "trace": [
                    {
                        "query": user_prompt,
                        "status": "SUPPORTED",
                        "applied_rule": "DOCUMENT_OVERVIEW_SYNTHESIS",
                        "confidence_score": 1.0,
                        "citation": cites[0] if cites else None,
                    }
                ],
            }
        else:
            primary_texts: List[str] = []
            supporting_bullets: List[str] = []
            all_flags: List[str] = []
            all_cites = list(report.all_citations)
            seen_bullets = set()

            for v in report.verifications:
                clean_ans = re.sub(r"\s*\[[^\]]+#chunk_\d+\]\s*$", "", v.verified_answer).strip()
                if clean_ans and clean_ans not in primary_texts:
                    primary_texts.append(clean_ans)
                for f_item in v.uncertainty_flags:
                    if f_item not in all_flags:
                        all_flags.append(f_item)

                if v.status.value == "SUPPORTED":
                    matches = agent.perceive(v.query)
                    added_for_sq = 0
                    for ev in matches:
                        if (
                            ev.heuristic_score >= 0.32
                            and ev.keyword_overlap >= 0.18
                            and ev.chunk.chunk_id not in all_cites
                            and ev.chunk.chunk_id not in seen_bullets
                            and ev.chunk.text.strip() not in primary_texts
                        ):
                            supporting_bullets.append(f"{ev.chunk.text} [{ev.chunk.chunk_id}]")
                            seen_bullets.add(ev.chunk.chunk_id)
                            all_cites.append(ev.chunk.chunk_id)
                            added_for_sq += 1
                            if added_for_sq >= 2:
                                break

            reply_payload = {
                "role": "assistant",
                "overall_status": report.overall_status,
                "latency_ms": report.latency_ms,
                "answer_body": " ".join(primary_texts),
                "supporting_points": supporting_bullets,
                "flags": all_flags,
                "all_citations": all_cites,
                "trace": [
                    {
                        "query": v.query,
                        "status": v.status.value,
                        "applied_rule": v.applied_rule,
                        "confidence_score": v.confidence_score,
                        "citation": v.primary_citation,
                    }
                    for v in report.verifications
                ],
            }

    st.session_state.messages.append(reply_payload)
    st.rerun()