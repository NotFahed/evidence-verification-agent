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
    f'<img src="{LOGO_SVG_URI}" alt="EV" style="width:34px;height:34px;border-radius:9px;display:inline-block;flex-shrink:0;filter:grayscale(100%) contrast(120%);border:1px solid rgba(203,213,225,0.34);" />'
    if LOGO_SVG_URI
    else '<span class="logo-mark">EV</span>'
)
LOGO_HTML_SM = (
    f'<img src="{LOGO_SVG_URI}" alt="EV" style="width:24px;height:24px;border-radius:6px;display:inline-block;flex-shrink:0;filter:grayscale(100%) contrast(120%);border:1px solid rgba(203,213,225,0.28);" />'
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
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

#MainMenu, footer, header, [data-testid="stSidebar"], [data-testid="collapsedControl"] {
    display: none !important;
}

@keyframes fogDrift {
    0% {
        transform: translate3d(-3%, -2%, 0) scale(1);
        opacity: 0.78;
    }
    50% {
        transform: translate3d(3%, 3%, 0) scale(1.06);
        opacity: 0.95;
    }
    100% {
        transform: translate3d(-3%, -2%, 0) scale(1);
        opacity: 0.78;
    }
}

@keyframes radarSpin {
    from {
        transform: translate(-50%, -50%) rotate(0deg);
    }
    to {
        transform: translate(-50%, -50%) rotate(360deg);
    }
}

@keyframes scanlineSweep {
    0% {
        transform: translateY(-10vh);
        opacity: 0;
    }
    15% {
        opacity: 0.24;
    }
    85% {
        opacity: 0.16;
    }
    100% {
        transform: translateY(110vh);
        opacity: 0;
    }
}

@keyframes gridScroll {
    0% {
        background-position: 0 0;
    }
    100% {
        background-position: 56px 56px;
    }
}

@keyframes vignettePulse {
    0%, 100% {
        opacity: 0.76;
    }
    50% {
        opacity: 0.9;
    }
}

@keyframes pulseDot {
    0%, 100% {
        transform: scale(1);
        opacity: 1;
    }
    50% {
        transform: scale(1.4);
        opacity: 0.5;
    }
}

html, body, .stApp {
    background-color: #0b0f14 !important;
    color: #f8fafc !important;
    font-family: 'Inter', sans-serif !important;
}

[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMain"] > div {
    background: transparent !important;
}

[data-testid="stElementContainer"]:has(.noir-bg) {
    height: 0 !important;
    min-height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    overflow: visible !important;
}

.noir-bg {
    position: fixed;
    inset: 0;
    z-index: 0;
    pointer-events: none;
    overflow: hidden;
    background: radial-gradient(circle at 50% 18%, #16202e 0%, #0d131b 56%, #090d12 100%);
}

.noir-fog {
    position: absolute;
    inset: -15%;
    background:
        radial-gradient(circle at 22% 26%, rgba(148, 163, 184, 0.11) 0%, transparent 44%),
        radial-gradient(circle at 78% 70%, rgba(71, 85, 105, 0.16) 0%, transparent 48%),
        radial-gradient(circle at 52% 45%, rgba(100, 116, 139, 0.08) 0%, transparent 56%);
    filter: blur(36px);
    animation: fogDrift 22s ease-in-out infinite;
}

.noir-grid {
    position: absolute;
    inset: 0;
    background-image:
        linear-gradient(to right, rgba(203, 213, 225, 0.038) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(203, 213, 225, 0.038) 1px, transparent 1px);
    background-size: 56px 56px;
    mask-image: radial-gradient(circle at 50% 44%, rgba(0, 0, 0, 0.9) 0%, transparent 76%);
    -webkit-mask-image: radial-gradient(circle at 50% 44%, rgba(0, 0, 0, 0.9) 0%, transparent 76%);
    animation: gridScroll 28s linear infinite;
}

.noir-radar {
    position: absolute;
    top: 50%;
    left: 50%;
    width: 135vmax;
    height: 135vmax;
    border-radius: 50%;
    background: conic-gradient(
        from 0deg,
        transparent 0deg,
        transparent 310deg,
        rgba(203, 213, 225, 0.015) 334deg,
        rgba(203, 213, 225, 0.055) 357deg,
        transparent 360deg
    );
    animation: radarSpin 20s linear infinite;
}

.noir-scanline {
    position: absolute;
    left: 0;
    right: 0;
    top: 0;
    height: 1px;
    background: linear-gradient(
        90deg,
        transparent 0%,
        rgba(203, 213, 225, 0.14) 25%,
        rgba(226, 232, 240, 0.28) 50%,
        rgba(203, 213, 225, 0.14) 75%,
        transparent 100%
    );
    box-shadow: 0 0 18px 2px rgba(148, 163, 184, 0.1);
    animation: scanlineSweep 11s linear infinite;
}

.noir-grain {
    position: absolute;
    inset: 0;
    opacity: 0.03;
    background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='0.5'/%3E%3C/svg%3E");
}

.noir-vignette {
    position: absolute;
    inset: 0;
    background: radial-gradient(
        ellipse at center,
        transparent 44%,
        rgba(7, 10, 14, 0.48) 80%,
        rgba(7, 10, 14, 0.86) 100%
    );
    animation: vignettePulse 9s ease-in-out infinite;
}

@media (prefers-reduced-motion: reduce) {
    .noir-fog, .noir-grid, .noir-radar, .noir-scanline, .noir-vignette, .status-dot {
        animation: none !important;
    }
}

.block-container,
[data-testid="stMainBlockContainer"] {
    position: relative !important;
    z-index: 2 !important;
    max-width: 980px !important;
    padding-top: 1.25rem !important;
    padding-bottom: 6.5rem !important;
}

[data-testid="stBottom"],
[data-testid="stBottom"] > div,
[data-testid="stBottomBlockContainer"] {
    background: linear-gradient(to top, rgba(11, 15, 20, 0.98) 68%, rgba(11, 15, 20, 0) 100%) !important;
    z-index: 5 !important;
}

[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] label {
    color: #f1f5f9 !important;
    font-weight: 500 !important;
}

[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li {
    color: #e2e8f0 !important;
}

[data-testid="stMarkdownContainer"] strong {
    color: #f8fafc !important;
}

[data-testid="stMarkdownContainer"] a {
    color: #93c5fd !important;
}

code {
    background-color: rgba(30, 41, 59, 0.92) !important;
    color: #f8fafc !important;
    border: 1px solid rgba(148, 163, 184, 0.34) !important;
    border-radius: 5px !important;
    padding: 1px 6px !important;
    font-family: 'JetBrains Mono', monospace !important;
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
    background: linear-gradient(135deg, #f8fafc 0%, #94a3b8 100%);
    color: #0b0f14;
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
    background: linear-gradient(135deg, #f8fafc 0%, #94a3b8 100%);
    color: #0b0f14;
    font-size: 0.65rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    flex-shrink: 0;
}

.brand-name {
    font-size: 1.25rem;
    font-weight: 700;
    color: #f8fafc;
    letter-spacing: -0.015em;
}

.doc-pill {
    display: inline-flex;
    align-items: center;
    padding: 4px 12px;
    border-radius: 999px;
    background-color: rgba(17, 24, 34, 0.88);
    border: 1px solid rgba(148, 163, 184, 0.36);
    color: #e2e8f0;
    font-size: 0.78rem;
    font-weight: 500;
    font-family: 'JetBrains Mono', monospace;
    white-space: normal;
    word-break: normal;
    overflow-wrap: break-word;
    backdrop-filter: blur(8px);
}

.noir-divider {
    border: none;
    border-top: 1px solid rgba(148, 163, 184, 0.22);
    margin: 0.7rem 0 1.1rem 0;
}

.welcome-header {
    text-align: center;
    margin-top: 2.2rem;
    margin-bottom: 1.8rem;
}

.welcome-title {
    font-size: 2.8rem;
    font-weight: 700;
    letter-spacing: 0.01em;
    color: #f8fafc;
    text-shadow: 0 2px 24px rgba(148, 163, 184, 0.22);
    margin-bottom: 0.5rem;
}

.welcome-sub {
    font-size: 1rem;
    color: #cbd5e1;
    max-width: 640px;
    margin: 0 auto;
    line-height: 1.65;
}

[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: rgba(15, 21, 30, 0.9) !important;
    border: 1px solid rgba(148, 163, 184, 0.28) !important;
    border-radius: 16px !important;
    padding: 1.2rem 1.4rem !important;
    backdrop-filter: blur(12px) !important;
    -webkit-backdrop-filter: blur(12px) !important;
    box-shadow: 0 16px 44px rgba(0, 0, 0, 0.55) !important;
}

[data-testid="stFileUploader"] section {
    background-color: rgba(11, 16, 23, 0.88) !important;
    border: 1.5px dashed rgba(148, 163, 184, 0.45) !important;
    border-radius: 12px !important;
}

[data-testid="stFileUploader"] section * {
    color: #e2e8f0 !important;
}

[data-testid="stFileUploader"] section small {
    color: #cbd5e1 !important;
}

[data-testid="stFileUploader"] section svg {
    fill: #f8fafc !important;
    color: #f8fafc !important;
}

[data-testid="stFileUploader"] section button {
    background-color: rgba(30, 41, 59, 0.95) !important;
    color: #f8fafc !important;
    border: 1px solid rgba(203, 213, 225, 0.42) !important;
    border-radius: 10px !important;
}

[data-testid="stFileUploader"] section button:hover {
    background-color: #f8fafc !important;
    border-color: #f8fafc !important;
    color: #0b0f14 !important;
}

[data-testid="stFileUploader"] section button:hover * {
    color: #0b0f14 !important;
}

[data-testid="stFileUploaderFile"] {
    background-color: rgba(17, 24, 34, 0.9) !important;
    border: 1px solid rgba(148, 163, 184, 0.25) !important;
    border-radius: 8px !important;
    padding: 4px 8px !important;
    color: #f1f5f9 !important;
}

[data-testid="stFileUploaderFile"] *,
[data-testid="stFileUploaderFile"] small {
    color: #e2e8f0 !important;
}

[data-testid="stFileUploaderFile"] svg {
    fill: #e2e8f0 !important;
}

[data-testid="stTextArea"] textarea {
    background-color: rgba(10, 14, 20, 0.95) !important;
    color: #f8fafc !important;
    caret-color: #f8fafc !important;
    border: 1px solid rgba(148, 163, 184, 0.34) !important;
    border-radius: 12px !important;
    font-size: 0.94rem !important;
    line-height: 1.55 !important;
}

[data-testid="stTextArea"] textarea::placeholder {
    color: #94a3b8 !important;
}

[data-testid="stTextArea"] textarea:focus {
    border-color: #f8fafc !important;
    box-shadow: 0 0 0 1px rgba(248, 250, 252, 0.4) !important;
}

.stButton button,
[data-testid="stPopover"] button,
[data-testid="stDownloadButton"] button {
    width: 100% !important;
    min-height: 44px !important;
    height: auto !important;
    background-color: rgba(20, 27, 38, 0.92) !important;
    color: #f8fafc !important;
    border: 1px solid rgba(148, 163, 184, 0.34) !important;
    border-radius: 10px !important;
    padding: 0.62rem 1rem !important;
    font-size: 0.86rem !important;
    font-weight: 500 !important;
    text-align: center !important;
    line-height: 1.42 !important;
    white-space: normal !important;
    word-break: normal !important;
    overflow-wrap: break-word !important;
    overflow: visible !important;
    text-overflow: clip !important;
    backdrop-filter: blur(8px) !important;
    transition: all 0.18s ease !important;
}

.stButton button p,
.stButton button [data-testid="stMarkdownContainer"] p,
[data-testid="stPopover"] button p,
[data-testid="stPopover"] button [data-testid="stMarkdownContainer"] p,
[data-testid="stDownloadButton"] button p,
[data-testid="stDownloadButton"] button [data-testid="stMarkdownContainer"] p {
    color: #f8fafc !important;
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
    background-color: #f8fafc !important;
    border-color: #f8fafc !important;
    color: #0b0f14 !important;
    box-shadow: 0 0 20px rgba(248, 250, 252, 0.18) !important;
}

.stButton button:hover p,
.stButton button:hover span,
.stButton button:hover [data-testid="stMarkdownContainer"] p,
[data-testid="stPopover"] button:hover p,
[data-testid="stPopover"] button:hover [data-testid="stMarkdownContainer"] p,
[data-testid="stDownloadButton"] button:hover p,
[data-testid="stDownloadButton"] button:hover [data-testid="stMarkdownContainer"] p {
    color: #0b0f14 !important;
}

[data-testid="stPopoverBody"],
[data-baseweb="popover"] > div {
    background-color: #111822 !important;
    color: #f8fafc !important;
    border: 1px solid rgba(148, 163, 184, 0.36) !important;
    border-radius: 14px !important;
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.8) !important;
}

[data-testid="stPopoverBody"] img {
    background-color: #ffffff;
    padding: 4px;
    border: 1px solid rgba(148, 163, 184, 0.3);
    border-radius: 8px;
}

div[data-testid="stMetricLabel"] p {
    color: #cbd5e1 !important;
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
}

div[data-testid="stMetricValue"] {
    color: #f8fafc !important;
    font-family: 'JetBrains Mono', monospace !important;
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
}

[data-testid="stMetricDelta"] > div,
[data-testid="stMetricDelta"] svg {
    color: #f1f5f9 !important;
    fill: #f1f5f9 !important;
}

[data-testid="stAlert"] {
    background-color: rgba(18, 25, 36, 0.94) !important;
    color: #f8fafc !important;
    border: 1px solid rgba(148, 163, 184, 0.32) !important;
    border-left: 3px solid #f8fafc !important;
    border-radius: 10px !important;
    backdrop-filter: blur(8px) !important;
}

[data-testid="stAlert"] p,
[data-testid="stAlert"] li,
[data-testid="stAlert"] strong,
[data-testid="stAlert"] span {
    color: #f8fafc !important;
}

[data-testid="stAlert"] code {
    background-color: rgba(11, 15, 20, 0.85) !important;
    color: #f8fafc !important;
}

[data-testid="stAlert"] svg {
    fill: #f8fafc !important;
}

.user-msg-row {
    display: flex;
    justify-content: flex-end;
    margin: 0.9rem 0 0.65rem 0;
}

.user-msg-bubble {
    background-color: rgba(30, 41, 59, 0.92);
    color: #f8fafc;
    border: 1px solid rgba(203, 213, 225, 0.32);
    padding: 0.85rem 1.2rem;
    border-radius: 16px 16px 4px 16px;
    max-width: 82%;
    font-size: 0.96rem;
    line-height: 1.58;
    word-break: normal;
    overflow-wrap: break-word;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.28);
}

.assistant-head {
    display: flex;
    align-items: center;
    gap: 8px;
    margin: 0.65rem 0 0.55rem 0;
    flex-wrap: wrap;
}

.assistant-name {
    font-size: 0.9rem;
    font-weight: 600;
    color: #f8fafc;
}

.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 11px;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 600;
    font-family: 'JetBrains Mono', monospace;
    letter-spacing: 0.01em;
    white-space: normal;
}

.status-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    display: inline-block;
    flex-shrink: 0;
}

.sb-supported {
    background-color: rgba(248, 250, 252, 0.14);
    color: #f8fafc;
    border: 1px solid rgba(248, 250, 252, 0.72);
}
.sb-supported .status-dot {
    background-color: #f8fafc;
    box-shadow: 0 0 8px rgba(248, 250, 252, 0.85);
}

.sb-contradicted {
    background-color: #f8fafc;
    color: #0b0f14;
    border: 1px solid #f8fafc;
}
.sb-contradicted .status-dot {
    background-color: #0b0f14;
    animation: pulseDot 1.3s ease-in-out infinite;
}

.sb-partial {
    background-color: rgba(226, 232, 240, 0.1);
    color: #f1f5f9;
    border: 1px dashed rgba(226, 232, 240, 0.62);
}
.sb-partial .status-dot {
    background-color: #e2e8f0;
}

.sb-insufficient {
    background-color: rgba(148, 163, 184, 0.12);
    color: #cbd5e1;
    border: 1px solid rgba(148, 163, 184, 0.44);
}
.sb-insufficient .status-dot {
    background-color: #cbd5e1;
}

.main-answer {
    font-size: 0.99rem;
    line-height: 1.72;
    color: #f8fafc;
    margin-bottom: 0.65rem;
    word-break: normal;
    overflow-wrap: break-word;
}

.detail-list {
    margin: 0.35rem 0 0.78rem 0;
    padding-left: 1.25rem;
    color: #e5e7eb;
    font-size: 0.94rem;
    line-height: 1.66;
    word-break: normal;
    overflow-wrap: break-word;
}

.detail-list li {
    margin-bottom: 0.44rem;
}

.cite-row {
    margin-top: 0.35rem;
    margin-bottom: 0.58rem;
}

.cite-tag {
    display: inline-block;
    background-color: rgba(30, 41, 59, 0.88);
    color: #f1f5f9;
    border: 1px solid rgba(148, 163, 184, 0.38);
    border-radius: 6px;
    padding: 3px 10px;
    font-size: 0.75rem;
    font-weight: 500;
    margin-right: 6px;
    margin-top: 5px;
    font-family: 'JetBrains Mono', monospace;
    white-space: normal;
    word-break: break-word;
}

[data-testid="stExpander"] details {
    background-color: rgba(15, 21, 30, 0.92) !important;
    border: 1px solid rgba(148, 163, 184, 0.28) !important;
    border-radius: 10px !important;
    backdrop-filter: blur(8px) !important;
}

[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p {
    color: #f1f5f9 !important;
    font-weight: 500 !important;
}

[data-testid="stExpander"] summary svg {
    fill: #e2e8f0 !important;
}

div[data-testid="stExpander"] code {
    white-space: pre-wrap !important;
    word-break: break-word !important;
}

.msg-divider {
    border: none;
    border-top: 1px solid rgba(148, 163, 184, 0.2);
    margin: 1.15rem 0 0.85rem 0;
}

[data-testid="stChatInput"] {
    max-width: 980px !important;
    margin: 0 auto !important;
}

[data-testid="stChatInput"] > div {
    background-color: rgba(17, 24, 34, 0.96) !important;
    border: 1px solid rgba(148, 163, 184, 0.42) !important;
    border-radius: 26px !important;
    padding: 4px 10px !important;
    box-shadow: 0 8px 30px rgba(0, 0, 0, 0.65) !important;
    backdrop-filter: blur(12px) !important;
}

[data-testid="stChatInput"] textarea {
    background-color: transparent !important;
    color: #f8fafc !important;
    caret-color: #f8fafc !important;
    font-size: 0.96rem !important;
}

[data-testid="stChatInput"] textarea::placeholder {
    color: #94a3b8 !important;
}

[data-testid="stChatInputSubmitButton"] {
    background-color: #f8fafc !important;
    color: #0b0f14 !important;
    border-radius: 50% !important;
}

[data-testid="stChatInputSubmitButton"] svg {
    fill: #0b0f14 !important;
    stroke: #0b0f14 !important;
}
</style>

<div class="noir-bg" aria-hidden="true">
<div class="noir-fog"></div>
<div class="noir-grid"></div>
<div class="noir-radar"></div>
<div class="noir-scanline"></div>
<div class="noir-grain"></div>
<div class="noir-vignette"></div>
</div>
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

st.markdown('<hr class="noir-divider">', unsafe_allow_html=True)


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
        f"{LOGO_HTML_SM}"
        f'<span class="assistant-name">EvidenceVerify</span>'
        f'<span class="status-badge {badge_cls}"><span class="status-dot"></span>{badge_text} &bull; {msg["latency_ms"]} ms</span>'
        f"</div>",
        unsafe_allow_html=True,
    )

    st.markdown(
        f'<div class="main-answer">{html.escape(msg["answer_body"])}</div>',
        unsafe_allow_html=True,
    )

    if msg.get("supporting_points"):
        items_html = "".join(
            f"<li>{html.escape(pt)}</li>" for pt in msg["supporting_points"]
        )
        st.markdown(f'<ul class="detail-list">{items_html}</ul>', unsafe_allow_html=True)

    for flag in msg.get("flags", []):
        st.warning(flag)

    if msg.get("all_citations"):
        tags_html = "".join(
            f'<span class="cite-tag">{html.escape(c)}</span>'
            for c in msg["all_citations"]
        )
        st.markdown(f'<div class="cite-row">{tags_html}</div>', unsafe_allow_html=True)

    if msg.get("trace"):
        with st.expander("Verification Trace & Logic Rules"):
            for idx, t in enumerate(msg["trace"], start=1):
                st.markdown(
                    f"**Sub-Query {idx}:** `{_safe_code(t['query'])}`  \n"
                    f"Status: `{_safe_code(t['status'])}`  \n"
                    f"Logic Rule: `{_safe_code(t['applied_rule'])}`  \n"
                    f"Score: `{_safe_code(t['confidence_score'])}`  \n"
                    f"Citation: `{_safe_code(t.get('citation') or 'None')}`"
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
                    key="doc_uploader",
                )
            with txt_col:
                notes_input = st.text_area(
                    "Or Paste Reference Text",
                    height=115,
                    placeholder="Paste lecture notes, articles, or policy text here...",
                    key="pasted_notes_area",
                )
                if st.button("Use Pasted Text", key="use_pasted_btn"):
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
            if st.button("Load Sample Corpus", key="load_sample_btn"):
                st.session_state.use_default_corpus = True
                st.rerun()

    else:
        kws = extract_top_keywords(active_chunks, top_n=6)
        ready_label = st.session_state.doc_title or "Sample Research Corpus"
        kw_text = f" Key topics: `{', '.join(kws)}`" if kws else ""
        st.info(
            f"**Document Ready:** **{ready_label}** — indexed **{len(active_chunks)} chunks**.{kw_text}"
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
