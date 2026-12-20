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

st.set_page_config(
    page_title="EvidenceVerify • AI Document Assistant",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- CLEAN CHATGPT / GEMINI LIGHT THEME CSS ---
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

#MainMenu, footer, header, [data-testid="stSidebar"], [data-testid="collapsedControl"] {
    display: none !important;
}

.stApp {
    background-color: #ffffff !important;
    color: #1f1f1f !important;
    font-family: 'Inter', sans-serif !important;
}

.block-container {
    max-width: 840px !important;
    padding-top: 1.2rem !important;
    padding-bottom: 6.5rem !important;
}

/* Top Navbar */
.brand-bar {
    display: flex;
    align-items: center;
    gap: 10px;
    padding-top: 4px;
}

.brand-name {
    font-size: 1.2rem;
    font-weight: 700;
    color: #1f1f1f;
    letter-spacing: -0.02em;
}

.doc-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 12px;
    border-radius: 999px;
    background-color: #f0f4f9;
    border: 1px solid #dce1e8;
    color: #1f1f1f;
    font-size: 0.78rem;
    font-weight: 600;
}

/* Welcome Screen */
.welcome-header {
    text-align: center;
    margin-top: 2rem;
    margin-bottom: 1.6rem;
}

.welcome-title {
    font-size: 2.35rem;
    font-weight: 700;
    letter-spacing: -0.03em;
    background: linear-gradient(90deg, #2563eb 0%, #7c3aed 55%, #db2777 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.35rem;
}

.welcome-sub {
    font-size: 1.02rem;
    color: #5f6368;
}

/* Center Upload Card */
[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #f8fafc !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 20px !important;
    padding: 1rem 1.2rem !important;
}

[data-testid="stFileUploader"] section {
    background-color: #ffffff !important;
    border: 1.5px dashed #94a3b8 !important;
    border-radius: 14px !important;
}

/* Suggestion Prompt Buttons */
.stButton button {
    width: 100% !important;
    background-color: #f0f4f9 !important;
    color: #1f1f1f !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 16px !important;
    padding: 0.8rem 1rem !important;
    font-size: 0.85rem !important;
    font-weight: 500 !important;
    text-align: left !important;
    line-height: 1.4 !important;
    transition: all 0.15s ease !important;
}

.stButton button:hover {
    background-color: #e3e9f2 !important;
    border-color: #cbd5e1 !important;
}

/* Popover & Download Buttons */
[data-testid="stPopover"] button, [data-testid="stDownloadButton"] button {
    background-color: #f0f4f9 !important;
    color: #1f1f1f !important;
    border: 1px solid #dce1e8 !important;
    border-radius: 999px !important;
    font-size: 0.8rem !important;
    font-weight: 600 !important;
    padding: 0.35rem 0.9rem !important;
}

/* User & Assistant Chat Bubbles */
[data-testid="stChatMessage"] {
    background-color: transparent !important;
    padding: 0.65rem 0 !important;
}

.user-msg-row {
    display: flex;
    justify-content: flex-end;
    margin: 0.4rem 0;
}

.user-msg-bubble {
    background-color: #f0f4f9;
    color: #1f1f1f;
    padding: 0.85rem 1.2rem;
    border-radius: 22px 22px 4px 22px;
    max-width: 78%;
    font-size: 0.96rem;
    line-height: 1.55;
}

.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    margin-bottom: 0.65rem;
}

.sb-supported { background-color: #e6f4ea; color: #137333; }
.sb-contradicted { background-color: #fce8e6; color: #c5221f; }
.sb-partial { background-color: #fef7e0; color: #b06000; }
.sb-insufficient { background-color: #f1f3f4; color: #3c4043; }

.main-answer {
    font-size: 0.98rem;
    line-height: 1.68;
    color: #1f1f1f;
    margin-bottom: 0.65rem;
}

.detail-list {
    margin: 0.4rem 0 0.8rem 0;
    padding-left: 1.2rem;
    color: #334155;
    font-size: 0.92rem;
    line-height: 1.6;
}

.detail-list li {
    margin-bottom: 0.4rem;
}

.cite-tag {
    display: inline-block;
    background-color: #eff6ff;
    color: #1d4ed8;
    border: 1px solid #dbeafe;
    border-radius: 8px;
    padding: 2px 9px;
    font-size: 0.76rem;
    font-weight: 600;
    margin-right: 6px;
    margin-top: 4px;
    font-family: 'JetBrains Mono', monospace;
}

/* Bottom Chat Input */
[data-testid="stChatInput"] {
    max-width: 840px !important;
    margin: 0 auto !important;
}

[data-testid="stChatInput"] > div {
    background-color: #f0f4f9 !important;
    border: 1px solid #dce1e8 !important;
    border-radius: 28px !important;
    padding: 4px 10px !important;
    box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05) !important;
}

[data-testid="stChatInput"] textarea {
    color: #1f1f1f !important;
    font-size: 0.96rem !important;
}
</style>
""",
    unsafe_allow_html=True,
)


def smart_chunk_text(raw_text: str, source_name: str, reliability: float, page_num: int = 0) -> List[DocumentChunk]:
    """Cleans PDF/text line breaks and builds coherent 2-3 sentence evidence chunks."""
    normalized = re.sub(r"\r\n?", "\n", raw_text)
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
            if len(buffer) + len(sent) <= 400:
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
    """Extracts frequent domain terms from the uploaded document."""
    extra_ignore = {
        "like", "also", "used", "using", "make", "made", "give", "name",
        "example", "examples", "question", "questions", "answer", "answers",
        "week", "long", "short", "things", "people", "could", "might", "would",
        "face", "both", "ways", "places", "someone", "something", "good", "bad",
        "must", "need", "needs", "part", "many", "most", "more", "some", "into",
        "from", "that", "this", "they", "them", "their", "with", "when", "what",
        "which", "where", "your", "does", "done", "doing", "mean", "means",
        "common", "handle", "three", "four", "five", "page", "slide", "notes",
    }
    words: List[str] = []
    for c in chunks[:50]:
        tokens = re.findall(r"\b[a-zA-Z]{4,}\b", c.text.lower())
        words.extend([t for t in tokens if t not in STOPWORDS and t not in extra_ignore])
    return [w for w, _ in Counter(words).most_common(top_n)]


def generate_starter_questions(chunks: List[DocumentChunk]) -> List[str]:
    """Generates 3 relevant starter prompts automatically from the uploaded document."""
    if not chunks:
        return []
    kws = extract_top_keywords(chunks, top_n=4)
    k1 = kws[0] if len(kws) > 0 else "main concepts"
    k2 = kws[1] if len(kws) > 1 else "definitions"
    return [
        "Summarize the main topics and key points in this document.",
        f"Explain {k1} and {k2} based on the uploaded file.",
        "What is the nuclear fusion reactor power output in Antarctica?",
    ]


def is_overview_request(query: str) -> bool:
    """Checks if the user is asking for a general summary or overview of the document."""
    q = query.lower().strip()
    overview_triggers = [
        "summarize", "summary", "overview", "what is this document about",
        "what is this file about", "what is this pdf about", "main points",
        "key points", "explain this document", "explain this file",
    ]
    return any(t in q for t in overview_triggers)


def build_markdown_report(messages: List[Dict[str, Any]], doc_name: str) -> str:
    """Generates a downloadable Markdown audit log of the chat session."""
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
            if m["all_citations"]:
                lines.append(f"**Citations:** `{', '.join(m['all_citations'])}`\n")
            lines.append("---\n")
    return "\n".join(lines)


# --- SESSION STATE ---
if "messages" not in st.session_state:
    st.session_state.messages = []
if "doc_chunks" not in st.session_state:
    st.session_state.doc_chunks = []
if "doc_title" not in st.session_state:
    st.session_state.doc_title = ""
if "use_default_corpus" not in st.session_state:
    st.session_state.use_default_corpus = False

# --- TOP HEADER BAR ---
col_brand, col_bench, col_export, col_reset = st.columns([3.5, 1.15, 1.25, 1.1])

with col_bench:
    with st.popover("📊 Benchmark"):
        st.markdown("**12-Query Evaluation Benchmark**")
        res_file = Path("evaluation_results.json")
        img_file = Path("evaluation_chart.png")
        if res_file.exists():
            data = json.loads(res_file.read_text(encoding="utf-8"))
            ours = data.get("Verification Agent (Ours)", {})
            base = data.get("Single-Pass Baseline", {})
            m1, m2 = st.columns(2)
            m1.metric("Accuracy", f"{ours.get('Verdict Accuracy (%)', 100)}%", f"+{round(ours.get('Verdict Accuracy (%)', 100) - base.get('Verdict Accuracy (%)', 66.7), 1)}%")
            m2.metric("Hallucination", f"{ours.get('Hallucination Rate (%)', 0)}%", f"{round(ours.get('Hallucination Rate (%)', 0) - base.get('Hallucination Rate (%)', 100), 1)}%")
        if img_file.exists():
            st.image(str(img_file))

with col_export:
    if st.session_state.messages:
        md_text = build_markdown_report(st.session_state.messages, st.session_state.doc_title or "Corpus")
        st.download_button(
            "📥 Export Chat",
            data=md_text,
            file_name="verification_session.md",
            mime="text/markdown",
        )

with col_reset:
    if st.button("New Chat"):
        st.session_state.messages = []
        st.session_state.doc_chunks = []
        st.session_state.doc_title = ""
        st.session_state.use_default_corpus = False
        st.rerun()

# Determine active chunks
if st.session_state.use_default_corpus:
    active_chunks = load_and_chunk_corpus("data/corpus")
    active_label = f"Default Viva Corpus ({len(active_chunks)} chunks)"
else:
    active_chunks = st.session_state.doc_chunks
    active_label = (
        f"{st.session_state.doc_title} ({len(active_chunks)} chunks)"
        if active_chunks
        else "No document loaded"
    )

with col_brand:
    st.markdown(
        f'<div class="brand-bar"><span class="brand-name">✨ EvidenceVerify</span><span class="doc-pill">📄 {html.escape(active_label)}</span></div>',
        unsafe_allow_html=True,
    )

st.markdown("<hr style='border:none; border-top:1px solid #f1f5f9; margin:0.6rem 0 1rem 0;'>", unsafe_allow_html=True)


# --- RENDER ASSISTANT MESSAGE ---
def render_assistant_reply(msg: Dict[str, Any]):
    status = msg["overall_status"]
    badge_cls = "sb-insufficient"
    badge_text = "○ Insufficient Evidence"
    if status == "FULLY_SUPPORTED":
        badge_cls = "sb-supported"
        badge_text = "✓ Verified from Document"
    elif status == "CONTAINS_CONTRADICTIONS":
        badge_cls = "sb-contradicted"
        badge_text = "✕ Contradiction Detected"
    elif status == "PARTIALLY_SUPPORTED":
        badge_cls = "sb-partial"
        badge_text = "⚠ Partially Supported"

    st.markdown(
        f'<div class="status-badge {badge_cls}">{badge_text} &bull; {msg["latency_ms"]} ms</div>',
        unsafe_allow_html=True,
    )

    st.markdown(f'<div class="main-answer">{html.escape(msg["answer_body"])}</div>', unsafe_allow_html=True)

    if msg.get("supporting_points"):
        items_html = "".join(f"<li>{html.escape(pt)}</li>" for pt in msg["supporting_points"])
        st.markdown(f'<ul class="detail-list">{items_html}</ul>', unsafe_allow_html=True)

    for flag in msg.get("flags", []):
        st.warning(flag)

    if msg.get("all_citations"):
        tags_html = "".join(f'<span class="cite-tag">📄 {html.escape(c)}</span>' for c in msg["all_citations"])
        st.markdown(tags_html, unsafe_allow_html=True)

    if msg.get("trace"):
        with st.expander("PEAS Agent & Logic Rule Trace (For Viva)"):
            for idx, t in enumerate(msg["trace"], start=1):
                st.markdown(
                    f"**Sub-Query {idx}:** `{t['query']}`  \n"
                    f"Status: `{t['status']}` | Rule: `{t['applied_rule']}` | Heuristic Score: `{t['confidence_score']}`"
                )


# --- MAIN VIEW: WELCOME + UPLOAD OR CHAT CONVERSATION ---
if not st.session_state.messages:
    st.markdown(
        """
<div class="welcome-header">
<div class="welcome-title">Hello, Fahad</div>
<div class="welcome-sub">Upload any PDF or paste your notes below, then ask any question about it.</div>
</div>
""",
        unsafe_allow_html=True,
    )

    # Prominent Centered Upload / Input Box when no document is loaded yet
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
                    placeholder="Paste lecture notes, rules, or any paragraph here...",
                )
                if st.button("Use Pasted Text"):
                    if notes_input.strip():
                        st.session_state.doc_chunks = smart_chunk_text(notes_input, "pasted_notes.txt", 1.0)
                        st.session_state.doc_title = "Pasted Notes"
                        st.rerun()

            # Auto-index immediately as soon as a file is selected
            if uploaded:
                extracted_chunks: List[DocumentChunk] = []
                names: List[str] = []
                for f in uploaded:
                    f.seek(0)
                    rel = get_source_reliability(f.name)
                    if f.name.lower().endswith(".txt"):
                        content = f.read().decode("utf-8", errors="ignore")
                        extracted_chunks.extend(smart_chunk_text(content, f.name, rel))
                        names.append(f.name)
                    elif f.name.lower().endswith(".pdf"):
                        reader = PdfReader(f)
                        for p_num, page in enumerate(reader.pages, start=1):
                            p_text = page.extract_text() or ""
                            extracted_chunks.extend(smart_chunk_text(p_text, f.name, rel, page_num=p_num))
                        names.append(f"{f.name} ({len(reader.pages)}p)")

                if extracted_chunks:
                    st.session_state.doc_chunks = extracted_chunks
                    st.session_state.doc_title = ", ".join(names)
                    st.rerun()

        st.write("")
        _, mid_btn, _ = st.columns([1.2, 1.6, 1.2])
        with mid_btn:
            if st.button("Or Load Default Benchmark Corpus (Viva Demo)"):
                st.session_state.use_default_corpus = True
                st.rerun()

    else:
        # Document is loaded! Show ready status + 3 auto-generated question cards
        kws = extract_top_keywords(active_chunks, top_n=6)
        st.info(f"**Document Ready!** Indexed **{len(active_chunks)} chunks**. Key topics detected: `{', '.join(kws)}`")

        starter_qs = (
            [
                "What percentage of renewable generation did solar power reach in 2026, and how much do HVDC transmission lines reduce power losses?",
                "Solar power capacity only reached 18% of total renewable generation in 2026.",
                "What is the nuclear fusion reactor power output in Antarctica?",
            ]
            if st.session_state.use_default_corpus
            else generate_starter_questions(active_chunks)
        )

        q_cols = st.columns(len(starter_qs))
        for col, q_item in zip(q_cols, starter_qs):
            if col.button(q_item):
                st.session_state["queued_prompt"] = q_item
                st.rerun()

else:
    # Render active chat history
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            st.markdown(
                f'<div class="user-msg-row"><div class="user-msg-bubble">{html.escape(msg["content"])}</div></div>',
                unsafe_allow_html=True,
            )
        else:
            with st.chat_message("assistant", avatar="✨"):
                render_assistant_reply(msg)

# --- BOTTOM PINNED CHAT INPUT ---
typed_prompt = st.chat_input("Ask any question about your uploaded document...")
user_prompt = typed_prompt or st.session_state.pop("queued_prompt", None)

if user_prompt:
    st.session_state.messages.append({"role": "user", "content": user_prompt})

    if not active_chunks:
        reply_payload = {
            "role": "assistant",
            "overall_status": "INSUFFICIENT_EVIDENCE",
            "latency_ms": 0.0,
            "answer_body": "Please upload a PDF/TXT file or paste text in the box above first, then ask your question.",
            "supporting_points": [],
            "flags": [],
            "all_citations": [],
            "trace": [],
        }
    else:
        agent = ResearchVerificationAgent(active_chunks, min_heuristic_threshold=0.22)
        report = agent.act(user_prompt)

        # Handle broad summary/overview queries cleanly across top document chunks
        if is_overview_request(user_prompt) and active_chunks:
            step = max(1, len(active_chunks) // 4)
            sampled = [active_chunks[i] for i in range(0, len(active_chunks), step)][:4]
            cites = [c.chunk_id for c in sampled]
            reply_payload = {
                "role": "assistant",
                "overall_status": "FULLY_SUPPORTED",
                "latency_ms": report.latency_ms,
                "answer_body": f"Here are the key sections and concepts extracted from {st.session_state.doc_title or 'the document'}:",
                "supporting_points": [f"{c.text} [{c.chunk_id}]" for c in sampled],
                "flags": [],
                "all_citations": cites,
                "trace": [
                    {
                        "query": user_prompt,
                        "status": "SUPPORTED",
                        "applied_rule": "DOCUMENT_OVERVIEW_SYNTHESIS",
                        "confidence_score": 1.0,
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
                            ev.heuristic_score >= 0.35
                            and ev.chunk.chunk_id not in all_cites
                            and ev.chunk.chunk_id not in seen_bullets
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
                    }
                    for v in report.verifications
                ],
            }

    st.session_state.messages.append(reply_payload)
    st.rerun()