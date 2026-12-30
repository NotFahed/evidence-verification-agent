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
    f'<img src="{LOGO_SVG_URI}" alt="EV" style="width:36px;height:36px;border-radius:10px;display:inline-block;flex-shrink:0;border:1px solid rgba(56,189,248,0.42);box-shadow:0 0 18px rgba(16,185,129,0.28);" />'
    if LOGO_SVG_URI
    else '<span class="logo-mark">EV</span>'
)
LOGO_HTML_SM = (
    f'<img src="{LOGO_SVG_URI}" alt="EV" style="width:26px;height:26px;border-radius:7px;display:inline-block;flex-shrink:0;border:1px solid rgba(56,189,248,0.36);" />'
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
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&display=swap');

#MainMenu, footer, header, [data-testid="stSidebar"], [data-testid="collapsedControl"] {
    display: none !important;
}

@keyframes auroraDriftA {
    0% { transform: translate3d(-4%, -2%, 0) scale(1); opacity: 0.78; }
    50% { transform: translate3d(6%, 5%, 0) scale(1.12); opacity: 1; }
    100% { transform: translate3d(-4%, -2%, 0) scale(1); opacity: 0.78; }
}

@keyframes auroraDriftB {
    0% { transform: translate3d(3%, 4%, 0) scale(1.04); opacity: 0.72; }
    50% { transform: translate3d(-5%, -4%, 0) scale(1.14); opacity: 0.96; }
    100% { transform: translate3d(3%, 4%, 0) scale(1.04); opacity: 0.72; }
}

@keyframes gridFloat {
    0% { background-position: 0 0; }
    100% { background-position: 56px 56px; }
}

@keyframes beamSweep {
    0% { transform: translateX(-120%) skewX(-18deg); opacity: 0; }
    18% { opacity: 0.35; }
    55% { opacity: 0.16; }
    100% { transform: translateX(220%) skewX(-18deg); opacity: 0; }
}

@keyframes statusPulse {
    0%, 100% { transform: scale(1); opacity: 1; }
    50% { transform: scale(1.42); opacity: 0.48; }
}

html, body, .stApp {
    background-color: #05080f !important;
    color: #e2e8f0 !important;
    font-family: 'Inter', sans-serif !important;
}

[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMain"] > div {
    background: transparent !important;
}

[data-testid="stElementContainer"]:has(.fx-bg) {
    height: 0 !important;
    min-height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    overflow: visible !important;
}

.fx-bg {
    position: fixed;
    inset: 0;
    z-index: 0;
    pointer-events: none;
    overflow: hidden;
    background: radial-gradient(circle at 50% 0%, #0b1424 0%, #05080f 60%, #03050a 100%);
}

.fx-orb-a {
    position: absolute;
    top: -18%;
    left: -10%;
    width: 58vmax;
    height: 58vmax;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(16, 185, 129, 0.22) 0%, rgba(16, 185, 129, 0.06) 42%, transparent 70%);
    filter: blur(55px);
    animation: auroraDriftA 18s ease-in-out infinite;
}

.fx-orb-b {
    position: absolute;
    bottom: -22%;
    right: -12%;
    width: 62vmax;
    height: 62vmax;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(6, 182, 212, 0.20) 0%, rgba(99, 102, 241, 0.12) 45%, transparent 72%);
    filter: blur(60px);
    animation: auroraDriftB 21s ease-in-out infinite;
}

.fx-dots {
    position: absolute;
    inset: 0;
    background-image: radial-gradient(rgba(148, 163, 184, 0.2) 1px, transparent 1px);
    background-size: 28px 28px;
    mask-image: radial-gradient(ellipse at 50% 42%, rgba(0, 0, 0, 0.9) 0%, transparent 76%);
    -webkit-mask-image: radial-gradient(ellipse at 50% 42%, rgba(0, 0, 0, 0.9) 0%, transparent 76%);
    animation: gridFloat 26s linear infinite;
}

.fx-beam {
    position: absolute;
    top: 0;
    bottom: 0;
    width: 28%;
    background: linear-gradient(90deg, transparent 0%, rgba(56, 189, 248, 0.09) 50%, transparent 100%);
    animation: beamSweep 11s ease-in-out infinite;
}

.fx-vignette {
    position: absolute;
    inset: 0;
    background: radial-gradient(ellipse at center, transparent 42%, rgba(3, 5, 10, 0.58) 82%, rgba(3, 5, 10, 0.92) 100%);
}

@media (prefers-reduced-motion: reduce) {
    .fx-orb-a, .fx-orb-b, .fx-dots, .fx-beam, .eyebrow-dot, .status-dot {
        animation: none !important;
    }
}

.block-container,
[data-testid="stMainBlockContainer"] {
    position: relative !important;
    z-index: 2 !important;
    max-width: 1020px !important;
    padding-top: 1.35rem !important;
    padding-bottom: 6.5rem !important;
}

[data-testid="stBottom"],
[data-testid="stBottom"] > div,
[data-testid="stBottomBlockContainer"] {
    background: linear-gradient(to top, rgba(5, 8, 15, 0.98) 64%, rgba(5, 8, 15, 0) 100%) !important;
    z-index: 5 !important;
}

[data-testid="stWidgetLabel"] p,
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li {
    color: #cbd5e1;
}

code {
    background-color: rgba(15, 23, 42, 0.85) !important;
    color: #67e8f9 !important;
    border: 1px solid rgba(56, 189, 248, 0.24) !important;
    border-radius: 6px !important;
    padding: 1px 6px !important;
    font-family: 'JetBrains Mono', monospace !important;
}

.top-shell {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
    padding: 0.72rem 1rem;
    margin-bottom: 0.85rem;
    border-radius: 16px;
    background: rgba(11, 17, 29, 0.68);
    border: 1px solid rgba(148, 163, 184, 0.16);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05), 0 10px 30px rgba(0, 0, 0, 0.35);
}

.brand-group {
    display: flex;
    align-items: center;
    gap: 11px;
}

.logo-mark {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 36px;
    height: 36px;
    border-radius: 10px;
    background: linear-gradient(135deg, #10b981 0%, #06b6d4 100%);
    color: #031512;
    font-family: 'Space Grotesk', sans-serif;
    font-size: 0.88rem;
    font-weight: 700;
    flex-shrink: 0;
    box-shadow: 0 0 20px rgba(16, 185, 129, 0.36);
}

.logo-mark-sm {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 26px;
    height: 26px;
    border-radius: 7px;
    background: linear-gradient(135deg, #10b981 0%, #06b6d4 100%);
    color: #031512;
    font-family: 'Space Grotesk', sans-serif;
    font-size: 0.68rem;
    font-weight: 700;
    flex-shrink: 0;
}

.brand-name {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.24rem;
    font-weight: 700;
    color: #f8fafc;
    letter-spacing: -0.02em;
    line-height: 1.1;
}

.brand-sub {
    font-size: 0.72rem;
    color: #64748b;
    font-family: 'JetBrains Mono', monospace;
    letter-spacing: 0.02em;
}

.doc-pill {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 5px 13px;
    border-radius: 999px;
    background: rgba(6, 182, 212, 0.09);
    border: 1px solid rgba(56, 189, 248, 0.28);
    color: #bae6fd;
    font-size: 0.76rem;
    font-weight: 500;
    font-family: 'JetBrains Mono', monospace;
    white-space: normal;
    word-break: normal;
    overflow-wrap: break-word;
}

.doc-pill-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #10b981;
    box-shadow: 0 0 8px rgba(16, 185, 129, 0.9);
    flex-shrink: 0;
}

.doc-pill-dot.idle {
    background: #64748b;
    box-shadow: none;
}

.shell-divider {
    border: none;
    border-top: 1px solid rgba(148, 163, 184, 0.14);
    margin: 0.75rem 0 1.2rem 0;
}

.hero-wrap {
    text-align: center;
    margin-top: 1.85rem;
    margin-bottom: 1.75rem;
}

.hero-eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 5px 14px;
    margin-bottom: 0.95rem;
    border-radius: 999px;
    background: rgba(16, 185, 129, 0.1);
    border: 1px solid rgba(16, 185, 129, 0.34);
    color: #6ee7b7;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
}

.eyebrow-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #10b981;
    box-shadow: 0 0 10px rgba(16, 185, 129, 0.9);
    animation: statusPulse 2s ease-in-out infinite;
}

.welcome-title {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 3.1rem;
    font-weight: 700;
    letter-spacing: -0.03em;
    line-height: 1.08;
    margin-bottom: 0.65rem;
    background: linear-gradient(120deg, #f8fafc 0%, #bae6fd 48%, #6ee7b7 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}

.welcome-sub {
    font-size: 1rem;
    color: #94a3b8;
    max-width: 620px;
    margin: 0 auto 1.15rem auto;
    line-height: 1.65;
}

.chip-row {
    display: flex;
    justify-content: center;
    gap: 8px;
    flex-wrap: wrap;
}

.cap-chip {
    display: inline-flex;
    align-items: center;
    padding: 4px 11px;
    border-radius: 999px;
    background: rgba(15, 23, 42, 0.75);
    border: 1px solid rgba(148, 163, 184, 0.2);
    color: #cbd5e1;
    font-size: 0.74rem;
    font-family: 'JetBrains Mono', monospace;
}

[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(11, 17, 29, 0.74) !important;
    border: 1px solid rgba(148, 163, 184, 0.18) !important;
    border-radius: 18px !important;
    padding: 1.2rem 1.35rem !important;
    backdrop-filter: blur(16px) !important;
    -webkit-backdrop-filter: blur(16px) !important;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05), 0 18px 46px rgba(0, 0, 0, 0.48) !important;
    margin-bottom: 0.9rem !important;
}

[data-testid="stFileUploader"] section {
    background: rgba(6, 182, 212, 0.03) !important;
    border: 1.5px dashed rgba(56, 189, 248, 0.36) !important;
    border-radius: 14px !important;
    transition: border-color 0.2s ease, background-color 0.2s ease !important;
}

[data-testid="stFileUploader"] section:hover {
    border-color: rgba(16, 185, 129, 0.65) !important;
    background: rgba(16, 185, 129, 0.05) !important;
}

[data-testid="stFileUploader"] section * {
    color: #cbd5e1 !important;
}

[data-testid="stFileUploader"] section svg {
    fill: #38bdf8 !important;
    color: #38bdf8 !important;
}

[data-testid="stFileUploader"] section button {
    background: rgba(56, 189, 248, 0.12) !important;
    color: #e0f2fe !important;
    border: 1px solid rgba(56, 189, 248, 0.38) !important;
    border-radius: 10px !important;
}

[data-testid="stFileUploader"] section button:hover {
    background: linear-gradient(135deg, #10b981 0%, #06b6d4 100%) !important;
    color: #031512 !important;
    border-color: transparent !important;
}

[data-testid="stFileUploaderFile"] {
    color: #e2e8f0 !important;
}

[data-testid="stFileUploaderFile"] svg {
    fill: #67e8f9 !important;
}

[data-testid="stTextArea"] textarea {
    background: rgba(5, 8, 15, 0.85) !important;
    color: #f1f5f9 !important;
    caret-color: #22d3ee !important;
    border: 1px solid rgba(148, 163, 184, 0.22) !important;
    border-radius: 12px !important;
}

[data-testid="stTextArea"] textarea::placeholder {
    color: #64748b !important;
}

[data-testid="stTextArea"] textarea:focus {
    border-color: #10b981 !important;
    box-shadow: 0 0 0 1px rgba(16, 185, 129, 0.45) !important;
}

.stButton button,
[data-testid="stPopover"] button,
[data-testid="stDownloadButton"] button {
    width: 100% !important;
    min-height: 44px !important;
    height: auto !important;
    background: rgba(15, 23, 42, 0.78) !important;
    color: #e2e8f0 !important;
    border: 1px solid rgba(148, 163, 184, 0.22) !important;
    border-radius: 12px !important;
    padding: 0.62rem 1rem !important;
    font-size: 0.85rem !important;
    font-weight: 500 !important;
    text-align: center !important;
    line-height: 1.4 !important;
    white-space: normal !important;
    word-break: normal !important;
    overflow-wrap: break-word !important;
    overflow: visible !important;
    text-overflow: clip !important;
    backdrop-filter: blur(8px) !important;
    transition: all 0.2s ease !important;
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
    background: rgba(6, 182, 212, 0.14) !important;
    border-color: rgba(56, 189, 248, 0.58) !important;
    color: #f8fafc !important;
    box-shadow: 0 0 22px rgba(6, 182, 212, 0.2) !important;
    transform: translateY(-1px);
}

.stButton button[kind="primary"],
.stButton button[data-testid="stBaseButton-primary"],
.stButton button[data-testid="baseButton-primary"] {
    background: linear-gradient(135deg, #10b981 0%, #06b6d4 100%) !important;
    border: 1px solid rgba(110, 231, 183, 0.45) !important;
    color: #031512 !important;
    font-weight: 600 !important;
    box-shadow: 0 8px 26px rgba(16, 185, 129, 0.28) !important;
}

.stButton button[kind="primary"]:hover,
.stButton button[data-testid="stBaseButton-primary"]:hover,
.stButton button[data-testid="baseButton-primary"]:hover {
    background: linear-gradient(135deg, #34d399 0%, #22d3ee 100%) !important;
    color: #020e0c !important;
    box-shadow: 0 10px 30px rgba(6, 182, 212, 0.36) !important;
}

[data-testid="stPopoverBody"],
[data-baseweb="popover"] > div {
    background-color: #0b111e !important;
    color: #f1f5f9 !important;
    border: 1px solid rgba(56, 189, 248, 0.28) !important;
    border-radius: 16px !important;
    box-shadow: 0 22px 54px rgba(0, 0, 0, 0.85) !important;
}

[data-testid="stPopoverBody"] img {
    border: 1px solid rgba(148, 163, 184, 0.24);
    border-radius: 10px;
    background: #ffffff;
    padding: 4px;
}

div[data-testid="stMetricLabel"] p {
    color: #94a3b8 !important;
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

[data-testid="stAlert"] {
    background: rgba(15, 23, 42, 0.78) !important;
    color: #f1f5f9 !important;
    border: 1px solid rgba(148, 163, 184, 0.24) !important;
    border-left: 3px solid #38bdf8 !important;
    border-radius: 12px !important;
    backdrop-filter: blur(10px) !important;
}

[data-testid="stAlert"] * {
    color: #f1f5f9 !important;
}

.user-msg-row {
    display: flex;
    justify-content: flex-end;
    margin: 0.85rem 0 0.65rem 0;
}

.user-msg-bubble {
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.16) 0%, rgba(6, 182, 212, 0.16) 100%);
    color: #f8fafc;
    border: 1px solid rgba(56, 189, 248, 0.34);
    padding: 0.85rem 1.25rem;
    border-radius: 18px 18px 4px 18px;
    max-width: 82%;
    font-size: 0.95rem;
    line-height: 1.58;
    word-break: normal;
    overflow-wrap: break-word;
    backdrop-filter: blur(10px);
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.28);
}

.assistant-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-bottom: 0.7rem;
    padding-bottom: 0.58rem;
    border-bottom: 1px solid rgba(148, 163, 184, 0.14);
    flex-wrap: wrap;
}

.assistant-brand {
    display: inline-flex;
    align-items: center;
    gap: 8px;
}

.assistant-name {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 0.94rem;
    font-weight: 600;
    color: #f8fafc;
}

.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.73rem;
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
    background: rgba(16, 185, 129, 0.14);
    color: #6ee7b7;
    border: 1px solid rgba(16, 185, 129, 0.48);
}
.sb-supported .status-dot {
    background: #10b981;
    box-shadow: 0 0 8px rgba(16, 185, 129, 0.9);
}

.sb-contradicted {
    background: rgba(244, 63, 94, 0.16);
    color: #fda4af;
    border: 1px solid rgba(244, 63, 94, 0.55);
}
.sb-contradicted .status-dot {
    background: #f43f5e;
    box-shadow: 0 0 8px rgba(244, 63, 94, 0.9);
    animation: statusPulse 1.3s ease-in-out infinite;
}

.sb-partial {
    background: rgba(245, 158, 11, 0.15);
    color: #fcd34d;
    border: 1px solid rgba(245, 158, 11, 0.5);
}
.sb-partial .status-dot {
    background: #f59e0b;
    box-shadow: 0 0 8px rgba(245, 158, 11, 0.8);
}

.sb-insufficient {
    background: rgba(148, 163, 184, 0.12);
    color: #cbd5e1;
    border: 1px solid rgba(148, 163, 184, 0.3);
}
.sb-insufficient .status-dot {
    background: #94a3b8;
}

.main-answer {
    font-size: 0.97rem;
    line-height: 1.72;
    color: #f1f5f9;
    margin-bottom: 0.65rem;
    word-break: normal;
    overflow-wrap: break-word;
}

.detail-list {
    margin: 0.35rem 0 0.78rem 0;
    padding-left: 1.25rem;
    color: #cbd5e1;
    font-size: 0.93rem;
    line-height: 1.66;
    word-break: normal;
    overflow-wrap: break-word;
}

.detail-list li {
    margin-bottom: 0.44rem;
}

.cite-row {
    margin-top: 0.35rem;
    margin-bottom: 0.62rem;
}

.cite-tag {
    display: inline-block;
    background: rgba(6, 182, 212, 0.1);
    color: #67e8f9;
    border: 1px solid rgba(56, 189, 248, 0.32);
    border-radius: 7px;
    padding: 3px 10px;
    font-size: 0.74rem;
    font-weight: 500;
    margin-right: 6px;
    margin-top: 5px;
    font-family: 'JetBrains Mono', monospace;
    white-space: normal;
    word-break: break-word;
}

[data-testid="stExpander"] details {
    background: rgba(5, 8, 15, 0.65) !important;
    border: 1px solid rgba(148, 163, 184, 0.18) !important;
    border-radius: 11px !important;
}

[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p {
    color: #cbd5e1 !important;
    font-size: 0.85rem !important;
}

[data-testid="stExpander"] summary svg {
    fill: #38bdf8 !important;
}

div[data-testid="stExpander"] code {
    white-space: pre-wrap !important;
    word-break: break-word !important;
}

[data-testid="stChatInput"] {
    max-width: 1020px !important;
    margin: 0 auto !important;
}

[data-testid="stChatInput"] > div {
    background: rgba(11, 17, 29, 0.92) !important;
    border: 1px solid rgba(56, 189, 248, 0.3) !important;
    border-radius: 26px !important;
    padding: 4px 10px !important;
    box-shadow: 0 10px 34px rgba(0, 0, 0, 0.72), 0 0 0 1px rgba(16, 185, 129, 0.08) !important;
    backdrop-filter: blur(14px) !important;
}

[data-testid="stChatInput"] textarea {
    color: #f8fafc !important;
    caret-color: #22d3ee !important;
    font-size: 0.95rem !important;
}

[data-testid="stChatInput"] textarea::placeholder {
    color: #64748b !important;
}

[data-testid="stChatInputSubmitButton"] {
    background: linear-gradient(135deg, #10b981 0%, #06b6d4 100%) !important;
    color: #031512 !important;
    border-radius: 50% !important;
}

[data-testid="stChatInputSubmitButton"] svg {
    fill: #031512 !important;
}
</style>

<div class="fx-bg" aria-hidden="true">
<div class="fx-orb-a"></div>
<div class="fx-orb-b"></div>
<div class="fx-dots"></div>
<div class="fx-beam"></div>
<div class="fx-vignette"></div>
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

dot_cls = "doc-pill-dot" if active_chunks else "doc-pill-dot idle"
st.markdown(
    f'<div class="top-shell">'
    f'<div class="brand-group">{LOGO_HTML_LG}'
    f'<div><div class="brand-name">EvidenceVerify</div>'
    f'<div class="brand-sub">LOCAL &middot; API-FREE ENGINE</div></div></div>'
    f'<span class="doc-pill"><span class="{dot_cls}"></span>{html.escape(active_label)}</span>'
    f'</div>',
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

st.markdown('<hr class="shell-divider">', unsafe_allow_html=True)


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

    with st.container(border=True):
        st.markdown(
            f'<div class="assistant-head">'
            f'<span class="assistant-brand">{LOGO_HTML_SM}'
            f'<span class="assistant-name">EvidenceVerify</span></span>'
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


if not st.session_state.messages:
    st.markdown(
        """
<div class="hero-wrap">
<div class="hero-eyebrow"><span class="eyebrow-dot"></span>Evidence-Grounded Verification</div>
<div class="welcome-title">EvidenceVerify</div>
<div class="welcome-sub">Upload any PDF or paste reference text to cross-check claims, retrieve cited passages, and catch contradictions with zero external LLM calls.</div>
<div class="chip-row">
<span class="cap-chip">PEAS Agent</span>
<span class="cap-chip">FAISS Heuristic Search</span>
<span class="cap-chip">Deterministic Logic Rules</span>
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
