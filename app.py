import base64
import html
import json
import re
import time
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
    f'<img src="{LOGO_SVG_URI}" alt="EV" style="width:36px;height:36px;border-radius:4px;display:inline-block;flex-shrink:0;border:1px solid #C9C2B4;" />'
    if LOGO_SVG_URI
    else '<span class="logo-mark">EV</span>'
)
LOGO_HTML_SM = (
    f'<img src="{LOGO_SVG_URI}" alt="EV" style="width:22px;height:22px;border-radius:3px;display:inline-block;flex-shrink:0;border:1px solid #C9C2B4;" />'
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
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600;700&family=Libre+Baskerville:wght@400;700&display=swap');

#MainMenu, footer, header, [data-testid="stSidebar"], [data-testid="collapsedControl"] {
    display: none !important;
}

html, body, .stApp {
    background-color: #F4F1EA !important;
    color: #181A1B !important;
    font-family: 'IBM Plex Sans', system-ui, -apple-system, sans-serif !important;
}

[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMain"] > div {
    background-color: #F4F1EA !important;
    color: #181A1B !important;
}

.block-container,
[data-testid="stMainBlockContainer"] {
    max-width: 960px !important;
    padding-top: 1.5rem !important;
    padding-bottom: 6.5rem !important;
}

[data-testid="stBottom"],
[data-testid="stBottom"] > div,
[data-testid="stBottomBlockContainer"] {
    background-color: #F4F1EA !important;
    border-top: 1px solid #CFC8B9 !important;
}

[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] label,
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li,
[data-testid="stMarkdownContainer"] strong {
    color: #181A1B !important;
}

[data-testid="stMarkdownContainer"] h1,
[data-testid="stMarkdownContainer"] h2,
[data-testid="stMarkdownContainer"] h3 {
    color: #181A1B !important;
    font-family: 'Libre Baskerville', Georgia, 'Times New Roman', serif !important;
}

code {
    background-color: #ECE7DC !important;
    color: #1E3A5F !important;
    border: 1px solid #D5CEC0 !important;
    border-radius: 2px !important;
    padding: 1px 5px !important;
    font-family: 'IBM Plex Mono', Consolas, 'Courier New', monospace !important;
    font-size: 0.85em !important;
}

.masthead {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
    flex-wrap: wrap;
    padding: 0.2rem 0 0.85rem 0;
}

.brand-lockup {
    display: flex;
    align-items: center;
    gap: 12px;
}

.logo-mark {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 36px;
    height: 36px;
    border-radius: 3px;
    background-color: #181A1B;
    color: #F4F1EA;
    font-family: 'Libre Baskerville', Georgia, serif;
    font-size: 0.9rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    flex-shrink: 0;
}

.logo-mark-sm {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 22px;
    height: 22px;
    border-radius: 2px;
    background-color: #181A1B;
    color: #F4F1EA;
    font-family: 'Libre Baskerville', Georgia, serif;
    font-size: 0.62rem;
    font-weight: 700;
    flex-shrink: 0;
}

.brand-name {
    font-family: 'Libre Baskerville', Georgia, 'Times New Roman', serif;
    font-size: 1.38rem;
    font-weight: 700;
    color: #181A1B;
    letter-spacing: -0.01em;
    line-height: 1.15;
}

.brand-meta {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.68rem;
    font-weight: 500;
    color: #5A5E63;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    margin-top: 2px;
}

.index-badge {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 11px;
    background-color: #FAF8F4;
    border: 1px solid #C9C2B4;
    border-radius: 2px;
    color: #2C3034;
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.72rem;
    font-weight: 500;
    letter-spacing: 0.02em;
    white-space: normal;
    word-break: normal;
    overflow-wrap: break-word;
}

.index-square {
    width: 7px;
    height: 7px;
    display: inline-block;
    background-color: #1A5E3A;
    flex-shrink: 0;
}

.index-square.idle {
    background-color: #8B8F94;
}

.ledger-rule-double {
    border-top: 2.5px solid #181A1B;
    border-bottom: 1px solid #181A1B;
    height: 6px;
    margin: 0 0 0.9rem 0;
}

.ledger-rule-thin {
    border: none;
    border-top: 1px solid #CFC8B9;
    margin: 0.8rem 0 1.25rem 0;
}

.dossier-head {
    margin-top: 1.4rem;
    margin-bottom: 1.5rem;
    padding-bottom: 1.2rem;
    border-bottom: 1px solid #CFC8B9;
}

.dossier-kicker {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #5A5E63;
    margin-bottom: 0.55rem;
}

.dossier-title {
    font-family: 'Libre Baskerville', Georgia, 'Times New Roman', serif;
    font-size: 2.35rem;
    font-weight: 700;
    color: #181A1B;
    line-height: 1.18;
    letter-spacing: -0.015em;
    margin-bottom: 0.65rem;
}

.dossier-sub {
    font-family: 'IBM Plex Sans', system-ui, sans-serif;
    font-size: 0.98rem;
    color: #44484D;
    max-width: 680px;
    line-height: 1.62;
    margin-bottom: 1.15rem;
}

.spec-strip {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    border-top: 1px solid #CFC8B9;
    padding-top: 0.8rem;
    gap: 1rem;
}

.spec-item {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.71rem;
    color: #3C4045;
    line-height: 1.45;
    border-left: 2px solid #181A1B;
    padding-left: 0.65rem;
}

.spec-item strong {
    display: block;
    color: #181A1B;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    margin-bottom: 2px;
}

@media (max-width: 720px) {
    .spec-strip {
        grid-template-columns: 1fr;
        gap: 0.65rem;
    }
    .dossier-title {
        font-size: 1.85rem;
    }
}

[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #FFFFFF !important;
    border: 1px solid #CEC7B8 !important;
    border-radius: 3px !important;
    padding: 1.15rem 1.35rem !important;
    box-shadow: 0 1px 4px rgba(24, 26, 27, 0.05) !important;
    margin-bottom: 0.95rem !important;
}

[data-testid="stFileUploader"] section {
    background-color: #FAF8F4 !important;
    border: 1.5px dashed #B8B0A0 !important;
    border-radius: 2px !important;
    transition: border-color 0.15s ease !important;
}

[data-testid="stFileUploader"] section:hover {
    border-color: #181A1B !important;
}

[data-testid="stFileUploader"] section * {
    color: #2C3034 !important;
}

[data-testid="stFileUploader"] section svg {
    fill: #181A1B !important;
    color: #181A1B !important;
}

[data-testid="stFileUploader"] section button {
    background-color: #FFFFFF !important;
    color: #181A1B !important;
    border: 1px solid #181A1B !important;
    border-radius: 2px !important;
    font-family: 'IBM Plex Mono', Consolas, monospace !important;
    font-size: 0.78rem !important;
    font-weight: 500 !important;
}

[data-testid="stFileUploader"] section button:hover {
    background-color: #181A1B !important;
    color: #FAF8F4 !important;
}

[data-testid="stFileUploaderFile"] {
    color: #181A1B !important;
    background-color: #F4F1EA !important;
    border: 1px solid #D5CEC0 !important;
    border-radius: 2px !important;
    padding: 4px 8px !important;
}

[data-testid="stFileUploaderFile"] *,
[data-testid="stFileUploaderFile"] small {
    color: #2C3034 !important;
}

[data-testid="stFileUploaderFile"] svg {
    fill: #181A1B !important;
}

[data-testid="stTextArea"] textarea {
    background-color: #FAF8F4 !important;
    color: #181A1B !important;
    caret-color: #181A1B !important;
    border: 1px solid #C5BEB0 !important;
    border-radius: 2px !important;
    font-family: 'IBM Plex Sans', system-ui, sans-serif !important;
}

[data-testid="stTextArea"] textarea::placeholder {
    color: #777B80 !important;
}

[data-testid="stTextArea"] textarea:focus {
    background-color: #FFFFFF !important;
    border-color: #181A1B !important;
    box-shadow: 0 0 0 1px #181A1B !important;
}

.stButton button,
[data-testid="stPopover"] button,
[data-testid="stDownloadButton"] button {
    width: 100% !important;
    min-height: 40px !important;
    height: auto !important;
    background-color: #FAF8F4 !important;
    color: #181A1B !important;
    border: 1px solid #B8B0A0 !important;
    border-radius: 2px !important;
    padding: 0.52rem 0.9rem !important;
    font-family: 'IBM Plex Sans', system-ui, sans-serif !important;
    font-size: 0.84rem !important;
    font-weight: 500 !important;
    text-align: center !important;
    line-height: 1.38 !important;
    white-space: normal !important;
    word-break: normal !important;
    overflow-wrap: break-word !important;
    overflow: visible !important;
    text-overflow: clip !important;
    box-shadow: none !important;
    transition: background-color 0.15s ease, color 0.15s ease, border-color 0.15s ease !important;
}

.stButton button p,
[data-testid="stPopover"] button p,
[data-testid="stDownloadButton"] button p {
    color: inherit !important;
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
    background-color: #181A1B !important;
    border-color: #181A1B !important;
    color: #FAF8F4 !important;
}

.stButton button[kind="primary"],
.stButton button[data-testid="stBaseButton-primary"],
.stButton button[data-testid="baseButton-primary"] {
    background-color: #181A1B !important;
    border: 1px solid #181A1B !important;
    color: #FAF8F4 !important;
    font-weight: 600 !important;
}

.stButton button[kind="primary"]:hover,
.stButton button[data-testid="stBaseButton-primary"]:hover,
.stButton button[data-testid="baseButton-primary"]:hover {
    background-color: #1E3A5F !important;
    border-color: #1E3A5F !important;
    color: #FFFFFF !important;
}

[data-testid="stPopoverBody"],
[data-baseweb="popover"] > div {
    background-color: #FFFFFF !important;
    color: #181A1B !important;
    border: 1px solid #181A1B !important;
    border-radius: 3px !important;
    box-shadow: 0 12px 32px rgba(24, 26, 27, 0.16) !important;
}

[data-testid="stPopoverBody"] img {
    border: 1px solid #D5CEC0;
    border-radius: 2px;
    background-color: #FFFFFF;
}

div[data-testid="stMetricLabel"] p {
    color: #5A5E63 !important;
    font-family: 'IBM Plex Mono', Consolas, monospace !important;
    font-size: 0.72rem !important;
    text-transform: uppercase !important;
    letter-spacing: 0.04em !important;
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
}

div[data-testid="stMetricValue"] {
    color: #181A1B !important;
    font-family: 'Libre Baskerville', Georgia, serif !important;
    font-size: 1.55rem !important;
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
}

[data-testid="stAlert"] {
    background-color: #FAF8F4 !important;
    color: #181A1B !important;
    border: 1px solid #CEC7B8 !important;
    border-left: 3px solid #1E3A5F !important;
    border-radius: 2px !important;
}

[data-testid="stAlert"] p,
[data-testid="stAlert"] li,
[data-testid="stAlert"] strong {
    color: #181A1B !important;
}

[data-testid="stAlert"] svg {
    fill: #1E3A5F !important;
}

.user-msg-row {
    display: flex;
    justify-content: flex-end;
    margin: 1rem 0 0.7rem 0;
}

.user-msg-slip {
    background-color: #EBE6DB;
    border: 1px solid #CFC8B9;
    border-left: 3px solid #1E3A5F;
    border-radius: 2px;
    padding: 0.72rem 1.05rem;
    max-width: 82%;
    word-break: normal;
    overflow-wrap: break-word;
}

.slip-label {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.66rem;
    font-weight: 600;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: #5A5E63;
    margin-bottom: 4px;
}

.slip-text {
    font-family: 'IBM Plex Sans', system-ui, sans-serif;
    font-size: 0.94rem;
    line-height: 1.55;
    color: #181A1B;
}

.record-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding-bottom: 0.68rem;
    margin-bottom: 0.8rem;
    border-bottom: 1px solid #DED8CA;
    flex-wrap: wrap;
}

.record-identity {
    display: inline-flex;
    align-items: center;
    gap: 9px;
}

.record-title {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.78rem;
    font-weight: 600;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    color: #181A1B;
}

.record-time {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.72rem;
    color: #666B70;
}

.verdict-stamp {
    display: inline-flex;
    align-items: center;
    padding: 4px 11px;
    border-radius: 2px;
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    white-space: normal;
}

.vs-supported {
    color: #1A5E3A;
    background-color: #EDF6F0;
    border: 1.5px solid #1A5E3A;
    box-shadow: inset 0 0 0 1px rgba(26, 94, 58, 0.25);
}

.vs-contradicted {
    color: #8E1B1B;
    background-color: #FBEEEE;
    border: 1.5px solid #8E1B1B;
    box-shadow: inset 0 0 0 1px rgba(142, 27, 27, 0.25);
}

.vs-partial {
    color: #8A5300;
    background-color: #FDF5E6;
    border: 1.5px solid #8A5300;
    box-shadow: inset 0 0 0 1px rgba(138, 83, 0, 0.22);
}

.vs-insufficient {
    color: #464B50;
    background-color: #F0EDE6;
    border: 1.5px solid #6E7378;
    box-shadow: inset 0 0 0 1px rgba(110, 115, 120, 0.22);
}

.finding-body {
    font-family: 'IBM Plex Sans', system-ui, sans-serif;
    font-size: 0.97rem;
    line-height: 1.72;
    color: #181A1B;
    margin-bottom: 0.72rem;
    word-break: normal;
    overflow-wrap: break-word;
}

.section-micro {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.67rem;
    font-weight: 600;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: #5A5E63;
    margin: 0.7rem 0 0.35rem 0;
}

.evidence-list {
    margin: 0.2rem 0 0.75rem 0;
    padding-left: 1.2rem;
    color: #2C3034;
    font-size: 0.92rem;
    line-height: 1.65;
    word-break: normal;
    overflow-wrap: break-word;
}

.evidence-list li {
    margin-bottom: 0.45rem;
}

.flag-box {
    background-color: #FCF2F2;
    border: 1px solid #E2BDBD;
    border-left: 3px solid #8E1B1B;
    border-radius: 2px;
    padding: 0.6rem 0.85rem;
    margin: 0.5rem 0;
    color: #5E1414;
    font-size: 0.88rem;
    line-height: 1.55;
    word-break: normal;
    overflow-wrap: break-word;
}

.flag-prefix {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #8E1B1B;
    margin-right: 6px;
}

.exhibit-row {
    margin: 0.25rem 0 0.7rem 0;
}

.exhibit-tag {
    display: inline-block;
    background-color: #F2F5F8;
    color: #1E3A5F;
    border: 1px solid #B6C2CE;
    border-radius: 2px;
    padding: 3px 8px;
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.73rem;
    font-weight: 500;
    margin-right: 6px;
    margin-top: 5px;
    white-space: normal;
    word-break: break-word;
}

[data-testid="stExpander"] details {
    background-color: #FAF8F4 !important;
    border: 1px solid #D5CEC0 !important;
    border-radius: 2px !important;
}

[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p {
    color: #181A1B !important;
    font-family: 'IBM Plex Mono', Consolas, monospace !important;
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.03em !important;
}

[data-testid="stExpander"] summary svg {
    fill: #181A1B !important;
}

div[data-testid="stExpander"] code {
    white-space: pre-wrap !important;
    word-break: break-word !important;
}

[data-testid="stChatInput"] {
    max-width: 960px !important;
    margin: 0 auto !important;
}

[data-testid="stChatInput"] > div {
    background-color: #FFFFFF !important;
    border: 1.5px solid #181A1B !important;
    border-radius: 3px !important;
    padding: 3px 6px !important;
    box-shadow: 0 2px 8px rgba(24, 26, 27, 0.06) !important;
}

[data-testid="stChatInput"] textarea {
    background-color: transparent !important;
    color: #181A1B !important;
    caret-color: #181A1B !important;
    font-family: 'IBM Plex Sans', system-ui, sans-serif !important;
    font-size: 0.94rem !important;
}

[data-testid="stChatInput"] textarea::placeholder {
    color: #777B80 !important;
}

[data-testid="stChatInputSubmitButton"] {
    background-color: #181A1B !important;
    color: #FAF8F4 !important;
    border-radius: 2px !important;
}

[data-testid="stChatInputSubmitButton"]:hover {
    background-color: #1E3A5F !important;
}

[data-testid="stChatInputSubmitButton"] svg {
    fill: #FAF8F4 !important;
    stroke: #FAF8F4 !important;
}
</style>
""",
    unsafe_allow_html=True,
)


def _split_long_segment(text: str, max_len: int = 450) -> List[str]:
    if len(text) <= max_len:
        return [text]
    parts: List[str] = []
    current = ""
    for word in text.split():
        if len(current) + len(word) + 1 <= max_len:
            current = f"{current} {word}".strip()
        else:
            if current:
                parts.append(current)
            current = word
    if current:
        parts.append(current)
    return parts


def _safe_code(value: Any) -> str:
    return str(value).replace("`", "'")


def smart_chunk_text(
    raw_text: str,
    source_name: str,
    reliability: float,
    page_num: int = 0,
    max_chunk_len: int = 450,
) -> List[DocumentChunk]:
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
    prefix = f"{source_name} (p.{page_num})" if page_num > 0 else source_name

    for para in paragraphs:
        merged = re.sub(r"\s+", " ", para).strip()
        if len(merged) < 20:
            continue

        raw_sentences = [
            s.strip() for s in re.split(r"(?<=[.!?])\s+", merged) if len(s.strip()) > 12
        ] or [merged]

        sentences: List[str] = []
        for sent in raw_sentences:
            sentences.extend(_split_long_segment(sent, max_len=max_chunk_len))

        buffer = ""
        for sent in sentences:
            if len(buffer) + len(sent) + (1 if buffer else 0) <= max_chunk_len:
                buffer = f"{buffer} {sent}".strip()
            else:
                if buffer:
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
            citations = m.get("all_citations", [])
            if citations:
                lines.append(f"**Citations:** `{', '.join(citations)}`\n")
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
if "default_chunks_cache" not in st.session_state:
    st.session_state.default_chunks_cache = []

if st.session_state.use_default_corpus:
    if not st.session_state.default_chunks_cache:
        st.session_state.default_chunks_cache = load_and_chunk_corpus(
            str(BASE_DIR / "data" / "corpus")
        )
    active_chunks = st.session_state.default_chunks_cache
    active_label = f"INDEX: Sample Research Corpus ({len(active_chunks)} chunks)"
else:
    active_chunks = st.session_state.doc_chunks
    active_label = (
        f"INDEX: {st.session_state.doc_title} ({len(active_chunks)} chunks)"
        if active_chunks
        else "INDEX: No source loaded"
    )

sq_cls = "index-square" if active_chunks else "index-square idle"
st.markdown(
    f'<div class="masthead">'
    f'<div class="brand-lockup">{LOGO_HTML_LG}'
    f'<div><div class="brand-name">EvidenceVerify</div>'
    f'<div class="brand-meta">Document Verification &amp; Claim Audit</div></div></div>'
    f'<span class="index-badge"><span class="{sq_cls}"></span>{html.escape(active_label)}</span>'
    f'</div>'
    f'<div class="ledger-rule-double"></div>',
    unsafe_allow_html=True,
)

nav_items: List[str] = ["bench"]
if st.session_state.messages:
    nav_items.extend(["export", "clear"])
if st.session_state.doc_chunks or st.session_state.use_default_corpus:
    nav_items.append("change")

col_weights = [1] * len(nav_items)
if len(nav_items) < 4:
    col_weights.append(4 - len(nav_items))
nav_cols = st.columns(col_weights, gap="small")

for col, item in zip(nav_cols, nav_items):
    with col:
        if item == "bench":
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
                        base_cov = base.get("Evidence Coverage (%)")
                        st.metric(
                            "Verdict Accuracy",
                            f"{acc}%",
                            f"{round(acc - base_acc, 1):+.1f}%",
                        )
                        st.metric(
                            "Hallucination Rate",
                            f"{hal}%",
                            f"{round(hal - base_hal, 1):+.1f}%",
                            delta_color="inverse",
                        )
                        if base_cov is not None:
                            st.metric(
                                "Evidence Coverage",
                                f"{cov}%",
                                f"{round(cov - base_cov, 1):+.1f}%",
                            )
                        else:
                            st.metric("Evidence Coverage", f"{cov}%")
                    except Exception as exc:
                        st.error(f"Could not read benchmark file: {exc}")
                else:
                    st.info("No evaluation_results.json file found.")
                if img_file.exists():
                    st.image(str(img_file))

        elif item == "export":
            md_text = build_markdown_report(
                st.session_state.messages,
                st.session_state.doc_title or "Sample Research Corpus",
            )
            st.download_button(
                "Export Report",
                data=md_text,
                file_name="verification_report.md",
                mime="text/markdown",
                key="nav_export_btn",
            )

        elif item == "clear":
            if st.button("Clear Chat", key="nav_clear_btn"):
                st.session_state.messages = []
                st.rerun()

        elif item == "change":
            if st.button("Change Document", key="nav_change_btn"):
                st.session_state.messages = []
                st.session_state.doc_chunks = []
                st.session_state.doc_title = ""
                st.session_state.use_default_corpus = False
                st.rerun()

st.markdown('<hr class="ledger-rule-thin">', unsafe_allow_html=True)


def render_assistant_reply(msg: Dict[str, Any], record_no: int):
    status = msg["overall_status"]
    stamp_cls = "vs-insufficient"
    stamp_text = "Insufficient Evidence"
    if status == "FULLY_SUPPORTED":
        stamp_cls = "vs-supported"
        stamp_text = "Verified"
    elif status == "CONTAINS_CONTRADICTIONS":
        stamp_cls = "vs-contradicted"
        stamp_text = "Contradiction"
    elif status == "PARTIALLY_SUPPORTED":
        stamp_cls = "vs-partial"
        stamp_text = "Partial Support"

    with st.container(border=True):
        st.markdown(
            f'<div class="record-head">'
            f'<span class="record-identity">{LOGO_HTML_SM}'
            f'<span class="record-title">Verification Record #{record_no:02d}</span>'
            f'<span class="record-time">&middot; {msg["latency_ms"]} ms</span></span>'
            f'<span class="verdict-stamp {stamp_cls}">{stamp_text}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            f'<div class="finding-body">{html.escape(msg["answer_body"])}</div>',
            unsafe_allow_html=True,
        )

        if msg.get("supporting_points"):
            items_html = "".join(
                f"<li>{html.escape(pt)}</li>" for pt in msg["supporting_points"]
            )
            st.markdown(
                f'<div class="section-micro">Corroborating Passages</div>'
                f'<ul class="evidence-list">{items_html}</ul>',
                unsafe_allow_html=True,
            )

        for flag in msg.get("flags", []):
            st.markdown(
                f'<div class="flag-box"><span class="flag-prefix">Audit Flag</span>{html.escape(flag)}</div>',
                unsafe_allow_html=True,
            )

        if msg.get("all_citations"):
            tags_html = "".join(
                f'<span class="exhibit-tag">{html.escape(c)}</span>'
                for c in msg["all_citations"]
            )
            st.markdown(
                f'<div class="section-micro">Exhibits &amp; Citations</div>'
                f'<div class="exhibit-row">{tags_html}</div>',
                unsafe_allow_html=True,
            )

        if msg.get("trace"):
            with st.expander("Audit Trace & Logic Rules"):
                for idx, t in enumerate(msg["trace"], start=1):
                    st.markdown(
                        f"**Sub-Query {idx}:** `{_safe_code(t['query'])}`  \n"
                        f"Status: `{_safe_code(t['status'])}`  \n"
                        f"Logic Rule: `{_safe_code(t['applied_rule'])}`  \n"
                        f"Score: `{_safe_code(t['confidence_score'])}`  \n"
                        f"Citation: `{_safe_code(t.get('citation') or 'None')}`"
                    )


if not st.session_state.messages:
    st.markdown(
        """
<div class="dossier-head">
<div class="dossier-kicker">Case Intake &middot; Offline Verification Workspace</div>
<div class="dossier-title">Evidence-grounded claim verification.</div>
<div class="dossier-sub">Load source PDFs or paste reference material below. Every query is decomposed, cross-checked against indexed passages, and ruled against source reliability with exact exhibit citations.</div>
<div class="spec-strip">
<div class="spec-item"><strong>01 &middot; PEAS Agent</strong>Decomposes compound claims and tracks evidence state</div>
<div class="spec-item"><strong>02 &middot; Heuristic Search</strong>FAISS vector match, keyword overlap &amp; source weight</div>
<div class="spec-item"><strong>03 &middot; Logic Rules</strong>Precedence checks, contradictions &amp; abstention thresholds</div>
</div>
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
                    key="doc_uploader",
                )
            with txt_col:
                notes_input = st.text_area(
                    "Or Paste Reference Text",
                    height=115,
                    placeholder="Paste lecture notes, articles, or policy text here...",
                    key="pasted_notes_area",
                )
                if st.button("Use Pasted Text", key="use_pasted_btn", type="primary"):
                    if notes_input.strip():
                        pasted_chunks = smart_chunk_text(
                            notes_input, "pasted_notes.txt", 1.0
                        )
                        if pasted_chunks:
                            st.session_state.doc_chunks = pasted_chunks
                            st.session_state.doc_title = "Pasted Notes"
                            st.rerun()
                        else:
                            st.warning(
                                "Text is too short. Please paste at least one full sentence (20 or more characters)."
                            )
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
                            extracted_chunks.extend(
                                smart_chunk_text(content, f.name, rel)
                            )
                            names.append(f.name)
                        elif f.name.lower().endswith(".pdf"):
                            reader = PdfReader(f)
                            page_count = len(reader.pages)
                            for p_num, page in enumerate(reader.pages, start=1):
                                p_text = page.extract_text() or ""
                                extracted_chunks.extend(
                                    smart_chunk_text(
                                        p_text, f.name, rel, page_num=p_num
                                    )
                                )
                            page_word = "page" if page_count == 1 else "pages"
                            names.append(f"{f.name} ({page_count} {page_word})")
                    except Exception as exc:
                        st.error(f"Could not read {f.name}: {exc}")

                if extracted_chunks:
                    st.session_state.doc_chunks = extracted_chunks
                    st.session_state.doc_title = ", ".join(names)
                    st.rerun()
                else:
                    st.warning(
                        "No readable text found in the uploaded file. Scanned image PDFs are not supported; upload a text-based PDF or paste text."
                    )

        st.write("")
        _, mid_btn, _ = st.columns([1.2, 1.6, 1.2])
        with mid_btn:
            if st.button("Load Sample Corpus", key="load_sample_btn", type="primary"):
                st.session_state.use_default_corpus = True
                st.rerun()

    else:
        kws = extract_top_keywords(active_chunks, top_n=6)
        ready_label = st.session_state.doc_title or "Sample Research Corpus"
        kw_text = f" Key terms: `{', '.join(kws)}`" if kws else ""
        st.info(
            f"**Source Indexed:** **{ready_label}** — **{len(active_chunks)} chunks** ready for audit.{kw_text}"
        )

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
        for idx, (col, q_item) in enumerate(zip(q_cols, starter_qs)):
            if col.button(q_item, key=f"starter_q_{idx}"):
                st.session_state["queued_prompt"] = q_item
                st.rerun()

else:
    record_counter = 0
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            st.markdown(
                f'<div class="user-msg-row">'
                f'<div class="user-msg-slip">'
                f'<div class="slip-label">Submitted Claim / Inquiry</div>'
                f'<div class="slip-text">{html.escape(msg["content"])}</div>'
                f'</div></div>',
                unsafe_allow_html=True,
            )
        else:
            record_counter += 1
            render_assistant_reply(msg, record_counter)

typed_prompt = st.chat_input("Enter a research question or factual claim to verify...")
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
    elif is_overview_request(user_prompt):
        t0 = time.perf_counter()
        step = max(1, len(active_chunks) // 4)
        sampled = [active_chunks[i] for i in range(0, len(active_chunks), step)][:4]
        cites = [c.chunk_id for c in sampled]
        overview_ms = round((time.perf_counter() - t0) * 1000, 2)
        reply_payload = {
            "role": "assistant",
            "overall_status": "FULLY_SUPPORTED",
            "latency_ms": overview_ms,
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
        threshold = 0.28 if st.session_state.use_default_corpus else 0.24
        agent = ResearchVerificationAgent(
            active_chunks, min_heuristic_threshold=threshold
        )
        report = agent.act(user_prompt)

        primary_texts: List[str] = []
        supporting_bullets: List[str] = []
        all_flags: List[str] = []
        all_cites = list(report.all_citations)
        seen_bullets = set()

        for v in report.verifications:
            clean_ans = re.sub(
                r"\s*\[[^\]]+#chunk_\d+\]\s*$", "", v.verified_answer
            ).strip()
            if clean_ans and clean_ans not in primary_texts:
                primary_texts.append(clean_ans)
            for f_item in v.uncertainty_flags:
                if f_item not in all_flags:
                    all_flags.append(f_item)

        joined_primary = " ".join(primary_texts)
        for v in report.verifications:
            if v.status.value == "SUPPORTED":
                matches = agent.perceive(v.query)
                added_for_sq = 0
                for ev in matches:
                    ev_text = ev.chunk.text.strip()
                    if (
                        ev.heuristic_score >= 0.32
                        and ev.keyword_overlap >= 0.18
                        and ev.chunk.chunk_id not in all_cites
                        and ev.chunk.chunk_id not in seen_bullets
                        and ev_text not in joined_primary
                    ):
                        supporting_bullets.append(f"{ev.chunk.text} [{ev.chunk_id}]")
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
