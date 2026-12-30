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
    f'<img src="{LOGO_SVG_URI}" alt="EV" style="width:40px;height:40px;border-radius:4px;display:inline-block;flex-shrink:0;border:1px solid #3A465C;" />'
    if LOGO_SVG_URI
    else '<span class="logo-mark">EV</span>'
)
LOGO_HTML_SM = (
    f'<img src="{LOGO_SVG_URI}" alt="EV" style="width:22px;height:22px;border-radius:3px;display:inline-block;flex-shrink:0;border:1px solid #3A465C;" />'
    if LOGO_SVG_URI
    else '<span class="logo-mark-sm">EV</span>'
)

st.set_page_config(
    page_title="EvidenceVerify // Forensic Workbench",
    page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else None,
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');

#MainMenu, footer, header, [data-testid="stSidebar"], [data-testid="collapsedControl"] {
    display: none !important;
}

html, body, .stApp {
    background-color: #0D1117 !important;
    color: #E6ECF5 !important;
    font-family: 'IBM Plex Sans', system-ui, -apple-system, sans-serif !important;
}

[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMain"] > div {
    background-color: #0D1117 !important;
    background-image: radial-gradient(rgba(148, 163, 184, 0.08) 1px, transparent 1px) !important;
    background-size: 24px 24px !important;
    color: #E6ECF5 !important;
}

.block-container,
[data-testid="stMainBlockContainer"] {
    max-width: 1320px !important;
    padding-top: 1.15rem !important;
    padding-bottom: 3rem !important;
}

[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] label,
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li,
[data-testid="stMarkdownContainer"] strong {
    color: #D9E2EE !important;
}

[data-testid="stMarkdownContainer"] h1,
[data-testid="stMarkdownContainer"] h2,
[data-testid="stMarkdownContainer"] h3,
[data-testid="stMarkdownContainer"] h4 {
    color: #F4F7FB !important;
    font-family: 'IBM Plex Sans', system-ui, sans-serif !important;
}

code {
    background-color: #192130 !important;
    color: #8FC1F7 !important;
    border: 1px solid #2B374D !important;
    border-radius: 3px !important;
    padding: 1px 5px !important;
    font-family: 'IBM Plex Mono', Consolas, monospace !important;
    font-size: 0.84em !important;
}

.cmd-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    flex-wrap: wrap;
    background-color: #131924;
    border: 1px solid #273142;
    border-top: 3px solid #D4A13E;
    border-radius: 4px;
    padding: 0.85rem 1.15rem;
    margin-bottom: 0.7rem;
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
    width: 40px;
    height: 40px;
    border-radius: 4px;
    background-color: #1B2434;
    border: 1px solid #D4A13E;
    color: #E8C272;
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.95rem;
    font-weight: 600;
    letter-spacing: 0.04em;
    flex-shrink: 0;
}

.logo-mark-sm {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 22px;
    height: 22px;
    border-radius: 3px;
    background-color: #1B2434;
    border: 1px solid #D4A13E;
    color: #E8C272;
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.62rem;
    font-weight: 600;
    flex-shrink: 0;
}

.brand-title {
    font-size: 1.28rem;
    font-weight: 700;
    color: #F4F7FB;
    letter-spacing: -0.01em;
    line-height: 1.15;
}

.brand-sub {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.69rem;
    color: #8E9DB2;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-top: 3px;
}

.hdr-right {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
}

.hdr-tag {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 5px 10px;
    background-color: #0E141D;
    border: 1px solid #2A3447;
    border-radius: 3px;
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.71rem;
    font-weight: 500;
    color: #C7D3E3;
    letter-spacing: 0.03em;
}

.sq-dot {
    width: 7px;
    height: 7px;
    display: inline-block;
    flex-shrink: 0;
    background-color: #2FB67C;
}

.sq-dot.idle {
    background-color: #6B778D;
}

.sq-dot.brass {
    background-color: #D4A13E;
}

.kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
    margin-bottom: 0.65rem;
}

.kpi-card {
    background-color: #131924;
    border: 1px solid #263041;
    border-left: 3px solid #3D4E68;
    border-radius: 4px;
    padding: 0.65rem 0.9rem;
}

.kpi-card.ok {
    border-left-color: #2FB67C;
}

.kpi-card.bad {
    border-left-color: #DC4C4C;
}

.kpi-card.warn {
    border-left-color: #D4A13E;
}

.kpi-label {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.66rem;
    color: #8E9DB2;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 3px;
}

.kpi-val {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 1.35rem;
    font-weight: 600;
    color: #F4F7FB;
    line-height: 1.15;
}

.kpi-meta {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.67rem;
    color: #6F7F96;
    margin-top: 2px;
}

.pipe-strip {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 6px;
    margin-bottom: 0.85rem;
}

.pipe-step {
    background-color: #111620;
    border: 1px solid #232C3C;
    border-radius: 3px;
    padding: 0.42rem 0.65rem;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.67rem;
    color: #7D8DA4;
    letter-spacing: 0.04em;
}

.pipe-step.active {
    background-color: #16231F;
    border-color: #2A6E52;
    color: #A8E6CB;
}

.pipe-step.alert {
    background-color: #26181A;
    border-color: #7B3338;
    color: #F2B1B5;
}

.pipe-step.warn {
    background-color: #241E13;
    border-color: #7D6027;
    color: #F1D392;
}

.pipe-badge {
    font-size: 0.61rem;
    padding: 1px 5px;
    border-radius: 2px;
    border: 1px solid currentColor;
    opacity: 0.9;
}

@media (max-width: 900px) {
    .kpi-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
    .pipe-strip {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}

[data-testid="stTabs"] [data-baseweb="tab-list"] {
    gap: 6px;
    border-bottom: 1px solid #273142;
    padding-bottom: 0;
    margin-bottom: 0.9rem;
}

[data-testid="stTabs"] button {
    background-color: #121822 !important;
    border: 1px solid #263041 !important;
    border-bottom: none !important;
    border-radius: 4px 4px 0 0 !important;
    padding: 0.52rem 1rem !important;
    color: #96A5BA !important;
    font-family: 'IBM Plex Mono', Consolas, monospace !important;
    font-size: 0.76rem !important;
    font-weight: 500 !important;
    letter-spacing: 0.04em !important;
}

[data-testid="stTabs"] button p {
    color: inherit !important;
}

[data-testid="stTabs"] button:hover {
    background-color: #192231 !important;
    color: #F4F7FB !important;
}

[data-testid="stTabs"] button[aria-selected="true"] {
    background-color: #1B2434 !important;
    border-color: #D4A13E !important;
    border-bottom: 2px solid #D4A13E !important;
    color: #F4F7FB !important;
    font-weight: 600 !important;
}

[data-baseweb="tab-highlight"] {
    background-color: #D4A13E !important;
}

[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #131924 !important;
    border: 1px solid #273142 !important;
    border-radius: 4px !important;
    padding: 0.95rem 1.05rem !important;
    margin-bottom: 0.75rem !important;
}

[data-testid="stForm"] {
    background-color: #131924 !important;
    border: 1px solid #2C384C !important;
    border-left: 3px solid #D4A13E !important;
    border-radius: 4px !important;
    padding: 0.9rem 1rem !important;
    margin-bottom: 0.8rem !important;
}

.panel-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    border-bottom: 1px solid #253042;
    padding-bottom: 0.45rem;
    margin-bottom: 0.72rem;
}

.panel-title {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: #E8C272;
}

.panel-meta {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.67rem;
    color: #7D8DA4;
}

[data-testid="stFileUploader"] section {
    background-color: #0E141D !important;
    border: 1.5px dashed #394860 !important;
    border-radius: 4px !important;
}

[data-testid="stFileUploader"] section:hover {
    border-color: #D4A13E !important;
}

[data-testid="stFileUploader"] section * {
    color: #C7D3E3 !important;
}

[data-testid="stFileUploader"] section svg {
    fill: #D4A13E !important;
    color: #D4A13E !important;
}

[data-testid="stFileUploader"] section button {
    background-color: #192231 !important;
    color: #E6ECF5 !important;
    border: 1px solid #394860 !important;
    border-radius: 3px !important;
    font-family: 'IBM Plex Mono', Consolas, monospace !important;
    font-size: 0.75rem !important;
}

[data-testid="stFileUploader"] section button:hover {
    border-color: #D4A13E !important;
    color: #F4F7FB !important;
}

[data-testid="stFileUploaderFile"] {
    background-color: #0E141D !important;
    border: 1px solid #273142 !important;
    border-radius: 3px !important;
    padding: 4px 8px !important;
}

[data-testid="stFileUploaderFile"] *,
[data-testid="stFileUploaderFile"] small {
    color: #C7D3E3 !important;
}

[data-testid="stTextArea"] textarea,
[data-testid="stTextInput"] input {
    background-color: #0C1118 !important;
    color: #F1F5FA !important;
    caret-color: #D4A13E !important;
    border: 1px solid #2E3A4F !important;
    border-radius: 3px !important;
    font-family: 'IBM Plex Sans', system-ui, sans-serif !important;
}

[data-testid="stTextArea"] textarea::placeholder,
[data-testid="stTextInput"] input::placeholder {
    color: #69788F !important;
}

[data-testid="stTextArea"] textarea:focus,
[data-testid="stTextInput"] input:focus {
    border-color: #D4A13E !important;
    box-shadow: 0 0 0 1px rgba(212, 161, 62, 0.35) !important;
}

[data-baseweb="select"] > div {
    background-color: #0C1118 !important;
    border: 1px solid #2E3A4F !important;
    border-radius: 3px !important;
    color: #F1F5FA !important;
}

[data-baseweb="select"] * {
    color: #E6ECF5 !important;
}

[data-baseweb="popover"] > div,
[role="listbox"] {
    background-color: #161E2B !important;
    border: 1px solid #35435B !important;
    color: #E6ECF5 !important;
}

[role="option"] {
    background-color: #161E2B !important;
    color: #E6ECF5 !important;
}

[role="option"]:hover,
[aria-selected="true"][role="option"] {
    background-color: #243146 !important;
    color: #FFFFFF !important;
}

.stButton button,
[data-testid="stDownloadButton"] button,
[data-testid="stFormSubmitButton"] button {
    width: 100% !important;
    min-height: 38px !important;
    height: auto !important;
    background-color: #182130 !important;
    color: #DDE6F2 !important;
    border: 1px solid #314057 !important;
    border-radius: 3px !important;
    padding: 0.48rem 0.85rem !important;
    font-family: 'IBM Plex Mono', Consolas, monospace !important;
    font-size: 0.76rem !important;
    font-weight: 500 !important;
    text-align: center !important;
    line-height: 1.38 !important;
    white-space: normal !important;
    word-break: normal !important;
    overflow-wrap: break-word !important;
    transition: background-color 0.14s ease, border-color 0.14s ease, color 0.14s ease !important;
}

.stButton button p,
[data-testid="stDownloadButton"] button p,
[data-testid="stFormSubmitButton"] button p {
    color: inherit !important;
    white-space: normal !important;
    margin: 0 !important;
}

.stButton button:hover,
[data-testid="stDownloadButton"] button:hover,
[data-testid="stFormSubmitButton"] button:hover {
    background-color: #222F43 !important;
    border-color: #D4A13E !important;
    color: #FFFFFF !important;
}

.stButton button[kind="primary"],
.stButton button[data-testid="stBaseButton-primary"],
.stButton button[data-testid="baseButton-primary"],
[data-testid="stFormSubmitButton"] button[kind="primary"],
[data-testid="stFormSubmitButton"] button[data-testid="stBaseButton-primary"] {
    background-color: #D4A13E !important;
    border: 1px solid #D4A13E !important;
    color: #0D1117 !important;
    font-weight: 600 !important;
}

.stButton button[kind="primary"]:hover,
.stButton button[data-testid="stBaseButton-primary"]:hover,
.stButton button[data-testid="baseButton-primary"]:hover,
[data-testid="stFormSubmitButton"] button[kind="primary"]:hover,
[data-testid="stFormSubmitButton"] button[data-testid="stBaseButton-primary"]:hover {
    background-color: #E3B456 !important;
    border-color: #E3B456 !important;
    color: #090C11 !important;
}

[data-testid="stAlert"] {
    background-color: #151D2B !important;
    color: #E6ECF5 !important;
    border: 1px solid #2A3850 !important;
    border-left: 3px solid #4A90E2 !important;
    border-radius: 3px !important;
}

[data-testid="stAlert"] * {
    color: #E6ECF5 !important;
}

.record-card {
    background-color: #131924;
    border: 1px solid #273142;
    border-left: 4px solid #6B778D;
    border-radius: 4px;
    padding: 0.95rem 1.1rem;
    margin-bottom: 0.85rem;
}

.record-card.supported {
    border-left-color: #2FB67C;
}

.record-card.contradicted {
    border-left-color: #DC4C4C;
}

.record-card.partial {
    border-left-color: #D4A13E;
}

.record-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    flex-wrap: wrap;
    border-bottom: 1px solid #232D3E;
    padding-bottom: 0.55rem;
    margin-bottom: 0.65rem;
}

.rec-id-group {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.75rem;
    font-weight: 600;
    color: #E6ECF5;
    letter-spacing: 0.05em;
}

.rec-meta {
    font-weight: 400;
    color: #7D8DA4;
    font-size: 0.7rem;
}

.stamp {
    display: inline-flex;
    align-items: center;
    padding: 3px 9px;
    border-radius: 2px;
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.69rem;
    font-weight: 600;
    letter-spacing: 0.07em;
    text-transform: uppercase;
}

.stamp.supported {
    color: #5CE0A4;
    background-color: #102A21;
    border: 1px solid #2FB67C;
}

.stamp.contradicted {
    color: #FF8E8E;
    background-color: #2D1517;
    border: 1px solid #DC4C4C;
}

.stamp.partial {
    color: #F4C86A;
    background-color: #292011;
    border: 1px solid #D4A13E;
}

.stamp.insufficient {
    color: #AEBACB;
    background-color: #1A212E;
    border: 1px solid #59677E;
}

.claim-echo {
    background-color: #0E141D;
    border: 1px solid #222B3B;
    border-radius: 3px;
    padding: 0.5rem 0.75rem;
    margin-bottom: 0.7rem;
    font-size: 0.89rem;
    color: #C7D3E3;
    line-height: 1.5;
}

.claim-prefix {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.65rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    color: #D4A13E;
    text-transform: uppercase;
    margin-right: 7px;
}

.finding-text {
    font-size: 0.96rem;
    line-height: 1.66;
    color: #F1F5FA;
    margin-bottom: 0.68rem;
    word-break: normal;
    overflow-wrap: break-word;
}

.micro-lbl {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.65rem;
    font-weight: 600;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: #8293AA;
    margin: 0.65rem 0 0.3rem 0;
}

.ev-list {
    margin: 0.2rem 0 0.65rem 0;
    padding-left: 1.15rem;
    color: #C7D3E3;
    font-size: 0.89rem;
    line-height: 1.6;
}

.ev-list li {
    margin-bottom: 0.35rem;
}

.flag-strip {
    background-color: #2A1618;
    border: 1px solid #6E2E33;
    border-left: 3px solid #DC4C4C;
    border-radius: 3px;
    padding: 0.5rem 0.75rem;
    margin: 0.45rem 0;
    font-size: 0.86rem;
    color: #F6C5C8;
    line-height: 1.5;
}

.flag-tag {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.66rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #FF8E8E;
    margin-right: 7px;
}

.cite-chip {
    display: inline-block;
    background-color: #132033;
    color: #8FC1F7;
    border: 1px solid #2D4D76;
    border-radius: 3px;
    padding: 2px 7px;
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.71rem;
    margin: 3px 5px 0 0;
    word-break: break-word;
}

.sq-grid {
    display: flex;
    flex-direction: column;
    gap: 6px;
    margin-top: 0.35rem;
}

.sq-row {
    background-color: #0E141D;
    border: 1px solid #232D3E;
    border-radius: 3px;
    padding: 0.5rem 0.7rem;
}

.sq-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
    margin-bottom: 4px;
}

.sq-q {
    font-size: 0.84rem;
    color: #E6ECF5;
    font-weight: 500;
}

.sq-meta {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.68rem;
    color: #8E9DB2;
    margin-top: 4px;
    word-break: break-word;
}

.bar-wrap {
    margin: 4px 0;
}

.bar-head {
    display: flex;
    justify-content: space-between;
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.66rem;
    color: #9FB0C7;
    margin-bottom: 2px;
}

.bar-track {
    width: 100%;
    height: 6px;
    background-color: #1C2433;
    border-radius: 2px;
    overflow: hidden;
}

.bar-fill {
    height: 100%;
    border-radius: 2px;
    background-color: #4A90E2;
}

.bar-fill.green {
    background-color: #2FB67C;
}

.bar-fill.amber {
    background-color: #D4A13E;
}

.bar-fill.red {
    background-color: #DC4C4C;
}

.bar-fill.slate {
    background-color: #6E7E96;
}

.ins-card {
    background-color: #0E141D;
    border: 1px solid #232D3E;
    border-left: 3px solid #4A90E2;
    border-radius: 3px;
    padding: 0.6rem 0.72rem;
    margin-bottom: 0.55rem;
}

.ins-id {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.69rem;
    color: #8FC1F7;
    font-weight: 600;
    word-break: break-word;
    margin-bottom: 3px;
}

.ins-snippet {
    font-size: 0.79rem;
    color: #B4C1D3;
    line-height: 1.48;
    margin-bottom: 5px;
}

.roster-row {
    background-color: #0E141D;
    border: 1px solid #222B3B;
    border-radius: 3px;
    padding: 0.45rem 0.65rem;
    margin-bottom: 0.4rem;
}

.roster-top {
    display: flex;
    justify-content: space-between;
    gap: 8px;
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.7rem;
    color: #DCE5F2;
    margin-bottom: 3px;
    word-break: break-word;
}

.vault-card {
    background-color: #131924;
    border: 1px solid #263041;
    border-radius: 4px;
    padding: 0.7rem 0.9rem;
    margin-bottom: 0.55rem;
}

.vault-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
    margin-bottom: 0.4rem;
}

.vault-id {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.74rem;
    font-weight: 600;
    color: #8FC1F7;
}

.vault-text {
    font-size: 0.89rem;
    color: #DCE5F2;
    line-height: 1.58;
}

.log-table {
    width: 100%;
    border-collapse: collapse;
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.69rem;
}

.log-table th {
    text-align: left;
    color: #7E8FA6;
    border-bottom: 1px solid #273142;
    padding: 4px 5px;
    font-weight: 600;
    text-transform: uppercase;
}

.log-table td {
    color: #D2DCEB;
    border-bottom: 1px solid #1C2432;
    padding: 5px 5px;
    vertical-align: top;
}

.spec-card {
    background-color: #131924;
    border: 1px solid #263041;
    border-top: 2px solid #D4A13E;
    border-radius: 4px;
    padding: 0.9rem 1rem;
    margin-bottom: 0.75rem;
}

.spec-head {
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.75rem;
    font-weight: 600;
    color: #E8C272;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    margin-bottom: 0.5rem;
}

.spec-body {
    font-size: 0.89rem;
    color: #CED8E6;
    line-height: 1.6;
}

.formula-box {
    background-color: #0B1017;
    border: 1px solid #2E3D56;
    border-radius: 3px;
    padding: 0.7rem 0.9rem;
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.83rem;
    color: #8FC1F7;
    margin: 0.55rem 0;
    overflow-x: auto;
}

.chart-frame {
    background-color: #FFFFFF;
    border: 1px solid #2B3648;
    border-radius: 4px;
    padding: 8px;
}

.empty-box {
    background-color: #0E141D;
    border: 1px dashed #2E3B50;
    border-radius: 4px;
    padding: 1rem;
    text-align: center;
    color: #8293AA;
    font-family: 'IBM Plex Mono', Consolas, monospace;
    font-size: 0.74rem;
    line-height: 1.55;
}

[data-testid="stExpander"] details {
    background-color: #0E141D !important;
    border: 1px solid #273142 !important;
    border-radius: 3px !important;
}

[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p {
    color: #C7D3E3 !important;
    font-family: 'IBM Plex Mono', Consolas, monospace !important;
    font-size: 0.74rem !important;
    font-weight: 500 !important;
}

[data-testid="stExpander"] summary svg {
    fill: #D4A13E !important;
}

div[data-testid="stExpander"] code {
    white-space: pre-wrap !important;
    word-break: break-word !important;
}

.stSlider [data-baseweb="slider"] div[role="slider"] {
    background-color: #D4A13E !important;
}
</style>
""",
    unsafe_allow_html=True,
)


def _clamp_pct(val: Any) -> int:
    try:
        num = float(val)
    except Exception:
        return 0
    return int(max(0, min(100, round(num * 100))))


def _safe_code(value: Any) -> str:
    return str(value).replace("`", "'")


def _status_meta(status: str) -> Dict[str, str]:
    s = (status or "").upper()
    if s in {"FULLY_SUPPORTED", "SUPPORTED"}:
        return {"cls": "supported", "bar": "green", "label": "VERIFIED"}
    if s in {"CONTAINS_CONTRADICTIONS", "CONTRADICTED", "CONTRADICTION"}:
        return {"cls": "contradicted", "bar": "red", "label": "CONTRADICTION"}
    if s in {"PARTIALLY_SUPPORTED", "PARTIAL"}:
        return {"cls": "partial", "bar": "amber", "label": "PARTIAL SUPPORT"}
    return {"cls": "insufficient", "bar": "slate", "label": "INSUFFICIENT"}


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


def extract_top_keywords(chunks: List[DocumentChunk], top_n: int = 8) -> List[tuple]:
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
    for c in chunks[:120]:
        tokens = re.findall(r"\b[a-zA-Z]{4,}\b", c.text.lower())
        words.extend([t for t in tokens if t not in STOPWORDS and t not in extra_ignore])
    return Counter(words).most_common(top_n)


def generate_starter_questions(chunks: List[DocumentChunk]) -> List[Dict[str, str]]:
    if not chunks:
        return []
    kw_pairs = extract_top_keywords(chunks, top_n=4)
    k1 = kw_pairs[0][0] if len(kw_pairs) > 0 else "key concepts"
    k2 = kw_pairs[1][0] if len(kw_pairs) > 1 else "main rules"
    return [
        {
            "tag": "CASE TEST 01 // OVERVIEW",
            "query": "Summarize the main topics and key points in this document.",
        },
        {
            "tag": "CASE TEST 02 // TARGETED",
            "query": f"What does this document say about {k1} and {k2}?",
        },
        {
            "tag": "CASE TEST 03 // ABSTENTION TRAP",
            "query": "What is the nuclear fusion reactor power output in Antarctica?",
        },
    ]


def is_overview_request(query: str) -> bool:
    q = query.lower().strip()
    overview_triggers = [
        "summarize", "summary", "overview", "what is this document about",
        "what is this file about", "what is this pdf about", "main points",
        "key points", "explain this document", "explain this file",
    ]
    return any(t in q for t in overview_triggers)


def build_markdown_report(records: List[Dict[str, Any]], doc_name: str) -> str:
    lines = [
        "# EvidenceVerify — Forensic Claim Audit Report",
        f"**Source Index:** {doc_name}",
        f"**Total Audits:** {len(records)}",
        "",
        "---",
        "",
    ]
    for idx, r in enumerate(records, start=1):
        lines.append(f"## Record #{idx:02d} — `{r['overall_status']}`")
        lines.append(f"**Claim / Query:** {r['query']}")
        lines.append(
            f"**Threshold:** `{r.get('threshold', 'N/A')}` | **Latency:** `{r['latency_ms']} ms`"
        )
        lines.append("")
        lines.append(r["answer_body"])
        lines.append("")
        if r.get("supporting_points"):
            lines.append("**Corroborating Passages:**")
            for pt in r["supporting_points"]:
                lines.append(f"- {pt}")
            lines.append("")
        if r.get("flags"):
            for flag in r["flags"]:
                lines.append(f"> Audit Flag: {flag}")
            lines.append("")
        if r.get("all_citations"):
            lines.append(f"**Exhibit Citations:** `{', '.join(r['all_citations'])}`")
            lines.append("")
        lines.append("---\n")
    return "\n".join(lines)


def summarize_sources(chunks: List[DocumentChunk]) -> List[Dict[str, Any]]:
    grouped: Dict[str, Dict[str, Any]] = {}
    for c in chunks:
        if c.source_file not in grouped:
            grouped[c.source_file] = {
                "source_file": c.source_file,
                "count": 0,
                "reliability": float(c.reliability_weight),
            }
        grouped[c.source_file]["count"] += 1
    return sorted(
        grouped.values(), key=lambda x: (-x["reliability"], x["source_file"])
    )


if "audit_records" not in st.session_state:
    st.session_state.audit_records = []
if "doc_chunks" not in st.session_state:
    st.session_state.doc_chunks = []
if "doc_title" not in st.session_state:
    st.session_state.doc_title = ""
if "use_default_corpus" not in st.session_state:
    st.session_state.use_default_corpus = False
if "default_chunks_cache" not in st.session_state:
    st.session_state.default_chunks_cache = []
if "latest_inspector" not in st.session_state:
    st.session_state.latest_inspector = []
if "last_corpus_mode" not in st.session_state:
    st.session_state.last_corpus_mode = "none"
if "threshold_val" not in st.session_state:
    st.session_state.threshold_val = 0.28

if st.session_state.use_default_corpus:
    if not st.session_state.default_chunks_cache:
        st.session_state.default_chunks_cache = load_and_chunk_corpus(
            str(BASE_DIR / "data" / "corpus")
        )
    active_chunks = st.session_state.default_chunks_cache
    active_label = "Sample Research Corpus"
    corpus_mode = "sample"
else:
    active_chunks = st.session_state.doc_chunks
    active_label = st.session_state.doc_title if active_chunks else "No source loaded"
    corpus_mode = "custom" if active_chunks else "none"

if corpus_mode != st.session_state.last_corpus_mode:
    st.session_state.last_corpus_mode = corpus_mode
    st.session_state.threshold_val = 0.28 if corpus_mode == "sample" else 0.24

source_roster = summarize_sources(active_chunks)
records = st.session_state.audit_records
total_audits = len(records)
verified_count = sum(1 for r in records if r["overall_status"] == "FULLY_SUPPORTED")
conflict_count = sum(
    1 for r in records if r["overall_status"] == "CONTAINS_CONTRADICTIONS"
)
blocked_count = sum(
    1 for r in records if r["overall_status"] == "INSUFFICIENT_EVIDENCE"
)
latest_rec = records[-1] if records else None

sq_cls = "sq-dot" if active_chunks else "sq-dot idle"
status_text = "CORPUS ACTIVE" if active_chunks else "AWAITING SOURCE"

st.markdown(
    f'<div class="cmd-header">'
    f'<div class="brand-lockup">{LOGO_HTML_LG}'
    f'<div><div class="brand-title">EvidenceVerify</div>'
    f'<div class="brand-sub">UNIT A04 // Evidence-Grounded Claim Verification Workbench</div></div></div>'
    f'<div class="hdr-right">'
    f'<span class="hdr-tag"><span class="sq-dot brass"></span>OFFLINE &middot; ZERO API</span>'
    f'<span class="hdr-tag"><span class="{sq_cls}"></span>{status_text}</span>'
    f'</div></div>',
    unsafe_allow_html=True,
)

st.markdown(
    f'<div class="kpi-grid">'
    f'<div class="kpi-card"><div class="kpi-label">Indexed Evidence</div>'
    f'<div class="kpi-val">{len(active_chunks)}</div>'
    f'<div class="kpi-meta">{len(source_roster)} source file(s)</div></div>'
    f'<div class="kpi-card ok"><div class="kpi-label">Verified Claims</div>'
    f'<div class="kpi-val">{verified_count}</div>'
    f'<div class="kpi-meta">of {total_audits} audit(s)</div></div>'
    f'<div class="kpi-card bad"><div class="kpi-label">Conflicts Caught</div>'
    f'<div class="kpi-val">{conflict_count}</div>'
    f'<div class="kpi-meta">contradiction flags</div></div>'
    f'<div class="kpi-card warn"><div class="kpi-label">Hallucinations Blocked</div>'
    f'<div class="kpi-val">{blocked_count}</div>'
    f'<div class="kpi-meta">abstained &lt; {st.session_state.threshold_val:.2f}</div></div>'
    f'</div>',
    unsafe_allow_html=True,
)

p1_cls = "pipe-step active" if active_chunks else "pipe-step"
p1_tag = f"{len(active_chunks)} CHK" if active_chunks else "IDLE"
p2_cls = "pipe-step active" if latest_rec else "pipe-step"
p2_tag = f"{len(latest_rec.get('trace', []))} SQ" if latest_rec else "IDLE"
p3_cls = "pipe-step active" if latest_rec else "pipe-step"
p3_tag = f"{len(st.session_state.latest_inspector)} HIT" if latest_rec else "IDLE"
p4_cls = "pipe-step"
p4_tag = "IDLE"
p5_cls = "pipe-step"
p5_tag = "PENDING"
if latest_rec:
    st_name = latest_rec["overall_status"]
    if st_name == "CONTAINS_CONTRADICTIONS":
        p4_cls, p4_tag = "pipe-step alert", "CONFLICT"
        p5_cls, p5_tag = "pipe-step alert", "FLAGGED"
    elif st_name == "FULLY_SUPPORTED":
        p4_cls, p4_tag = "pipe-step active", "PASSED"
        p5_cls, p5_tag = "pipe-step active", f"{latest_rec['latency_ms']}MS"
    elif st_name == "PARTIALLY_SUPPORTED":
        p4_cls, p4_tag = "pipe-step warn", "MIXED"
        p5_cls, p5_tag = "pipe-step warn", "PARTIAL"
    else:
        p4_cls, p4_tag = "pipe-step warn", "ABSTAIN"
        p5_cls, p5_tag = "pipe-step warn", "BLOCKED"

st.markdown(
    f'<div class="pipe-strip">'
    f'<div class="{p1_cls}"><span>01 INGEST</span><span class="pipe-badge">{p1_tag}</span></div>'
    f'<div class="{p2_cls}"><span>02 DECOMPOSE</span><span class="pipe-badge">{p2_tag}</span></div>'
    f'<div class="{p3_cls}"><span>03 FAISS RANK</span><span class="pipe-badge">{p3_tag}</span></div>'
    f'<div class="{p4_cls}"><span>04 LOGIC CHECK</span><span class="pipe-badge">{p4_tag}</span></div>'
    f'<div class="{p5_cls}"><span>05 VERDICT</span><span class="pipe-badge">{p5_tag}</span></div>'
    f'</div>',
    unsafe_allow_html=True,
)


def run_verification(prompt_text: str, run_threshold: float):
    if not active_chunks:
        st.session_state.latest_inspector = []
        st.session_state.audit_records.append(
            {
                "query": prompt_text,
                "overall_status": "INSUFFICIENT_EVIDENCE",
                "latency_ms": 0.0,
                "threshold": run_threshold,
                "answer_body": "No source material is loaded in the active index. Load the Sample Corpus or upload a PDF/TXT document first.",
                "supporting_points": [],
                "flags": [],
                "all_citations": [],
                "trace": [],
            }
        )
        return

    if is_overview_request(prompt_text):
        t0 = time.perf_counter()
        step = max(1, len(active_chunks) // 4)
        sampled = [active_chunks[i] for i in range(0, len(active_chunks), step)][:4]
        cites = [c.chunk_id for c in sampled]
        overview_ms = round((time.perf_counter() - t0) * 1000, 2)
        st.session_state.latest_inspector = [
            {
                "sub_query": prompt_text,
                "chunk_id": c.chunk_id,
                "source_file": c.source_file,
                "text": c.text[:220] + ("..." if len(c.text) > 220 else ""),
                "heuristic_score": 1.0,
                "keyword_overlap": 1.0,
                "reliability": round(float(c.reliability_weight), 2),
                "semantic_score": None,
            }
            for c in sampled
        ]
        st.session_state.audit_records.append(
            {
                "query": prompt_text,
                "overall_status": "FULLY_SUPPORTED",
                "latency_ms": overview_ms,
                "threshold": run_threshold,
                "answer_body": f"Representative overview extracted across {active_label} ({len(active_chunks)} indexed chunks):",
                "supporting_points": [f"{c.text} [{c.chunk_id}]" for c in sampled],
                "flags": [],
                "all_citations": cites,
                "trace": [
                    {
                        "query": prompt_text,
                        "status": "SUPPORTED",
                        "applied_rule": "DOCUMENT_OVERVIEW_SYNTHESIS",
                        "confidence_score": 1.0,
                        "citation": cites[0] if cites else None,
                    }
                ],
            }
        )
        return

    agent = ResearchVerificationAgent(
        active_chunks, min_heuristic_threshold=run_threshold
    )
    report = agent.act(prompt_text)

    primary_texts: List[str] = []
    supporting_bullets: List[str] = []
    all_flags: List[str] = []
    all_cites = list(report.all_citations)
    seen_bullets = set()
    inspected: List[Dict[str, Any]] = []
    seen_inspected = set()

    for v in report.verifications:
        clean_ans = re.sub(
            r"\s*\[[^\]]+#chunk_\d+\]\s*$", "", v.verified_answer
        ).strip()
        if clean_ans and clean_ans not in primary_texts:
            primary_texts.append(clean_ans)
        for f_item in v.uncertainty_flags:
            if f_item not in all_flags:
                all_flags.append(f_item)

        matches = agent.perceive(v.query)
        for ev in matches[:3]:
            if ev.chunk.chunk_id not in seen_inspected:
                sem_val = getattr(ev, "semantic_similarity", None)
                if sem_val is None:
                    sem_val = getattr(ev, "vector_score", None)
                if sem_val is None:
                    sem_val = getattr(ev, "cosine_similarity", None)
                sem_out = (
                    round(float(sem_val), 3)
                    if isinstance(sem_val, (int, float))
                    and not isinstance(sem_val, bool)
                    else None
                )
                inspected.append(
                    {
                        "sub_query": v.query,
                        "chunk_id": ev.chunk.chunk_id,
                        "source_file": ev.chunk.source_file,
                        "text": ev.chunk.text[:210]
                        + ("..." if len(ev.chunk.text) > 210 else ""),
                        "heuristic_score": round(float(ev.heuristic_score), 3),
                        "keyword_overlap": round(float(ev.keyword_overlap), 3),
                        "reliability": round(float(ev.chunk.reliability_weight), 2),
                        "semantic_score": sem_out,
                    }
                )
                seen_inspected.add(ev.chunk.chunk_id)

    joined_primary = " ".join(primary_texts)
    for v in report.verifications:
        if v.status.value == "SUPPORTED":
            matches = agent.perceive(v.query)
            added_for_sq = 0
            for ev in matches:
                ev_text = ev.chunk.text.strip()
                if (
                    ev.heuristic_score >= max(0.30, run_threshold)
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

    inspected.sort(key=lambda x: -x["heuristic_score"])
    st.session_state.latest_inspector = inspected[:5]

    st.session_state.audit_records.append(
        {
            "query": prompt_text,
            "overall_status": report.overall_status,
            "latency_ms": report.latency_ms,
            "threshold": round(float(run_threshold), 2),
            "answer_body": " ".join(primary_texts),
            "supporting_points": supporting_bullets,
            "flags": all_flags,
            "all_citations": all_cites,
            "trace": [
                {
                    "query": v.query,
                    "status": v.status.value,
                    "applied_rule": v.applied_rule,
                    "confidence_score": round(float(v.confidence_score), 3),
                    "citation": v.primary_citation,
                }
                for v in report.verifications
            ],
        }
    )


def render_record_card(rec: Dict[str, Any], rec_no: int):
    meta = _status_meta(rec["overall_status"])
    bullets_html = ""
    if rec.get("supporting_points"):
        li_items = "".join(
            f"<li>{html.escape(pt)}</li>" for pt in rec["supporting_points"]
        )
        bullets_html = (
            f'<div class="micro-lbl">Corroborating Passages</div>'
            f'<ul class="ev-list">{li_items}</ul>'
        )

    flags_html = "".join(
        f'<div class="flag-strip"><span class="flag-tag">Audit Flag</span>{html.escape(f_txt)}</div>'
        for f_txt in rec.get("flags", [])
    )

    cites_html = ""
    if rec.get("all_citations"):
        chips = "".join(
            f'<span class="cite-chip">{html.escape(c)}</span>'
            for c in rec["all_citations"]
        )
        cites_html = f'<div class="micro-lbl">Exhibit Citations</div><div>{chips}</div>'

    sq_html = ""
    if rec.get("trace"):
        sq_rows = []
        for idx, t in enumerate(rec["trace"], start=1):
            t_meta = _status_meta(t["status"])
            pct = _clamp_pct(t["confidence_score"])
            cite_str = t.get("citation") or "None"
            sq_rows.append(
                f'<div class="sq-row">'
                f'<div class="sq-top">'
                f'<span class="sq-q">{idx}. {html.escape(str(t["query"]))}</span>'
                f'<span class="stamp {t_meta["cls"]}">{t_meta["label"]}</span>'
                f'</div>'
                f'<div class="bar-wrap">'
                f'<div class="bar-head"><span>Confidence</span><span>{t["confidence_score"]}</span></div>'
                f'<div class="bar-track"><div class="bar-fill {t_meta["bar"]}" style="width:{pct}%;"></div></div>'
                f'</div>'
                f'<div class="sq-meta">RULE: {html.escape(str(t["applied_rule"]))} &nbsp;|&nbsp; EXHIBIT: {html.escape(str(cite_str))}</div>'
                f'</div>'
            )
        sq_html = (
            f'<div class="micro-lbl">Sub-Query Verification Matrix</div>'
            f'<div class="sq-grid">{"".join(sq_rows)}</div>'
        )

    card_html = (
        f'<div class="record-card {meta["cls"]}">'
        f'<div class="record-top">'
        f'<span class="rec-id-group">{LOGO_HTML_SM} RECORD #{rec_no:02d}'
        f'<span class="rec-meta">&middot; {rec["latency_ms"]} ms &middot; &tau;={rec.get("threshold", "-")}</span></span>'
        f'<span class="stamp {meta["cls"]}">{meta["label"]}</span>'
        f'</div>'
        f'<div class="claim-echo"><span class="claim-prefix">Claim</span>{html.escape(rec["query"])}</div>'
        f'<div class="finding-text">{html.escape(rec["answer_body"])}</div>'
        f'{bullets_html}'
        f'{flags_html}'
        f'{cites_html}'
        f'{sq_html}'
        f'</div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)

    if rec.get("trace"):
        with st.expander(f"Inspect Raw Trace — Record #{rec_no:02d}"):
            for idx, t in enumerate(rec["trace"], start=1):
                st.markdown(
                    f"**Sub-Query {idx}:** `{_safe_code(t['query'])}`  \n"
                    f"Status: `{_safe_code(t['status'])}`  \n"
                    f"Logic Rule: `{_safe_code(t['applied_rule'])}`  \n"
                    f"Score: `{_safe_code(t['confidence_score'])}`  \n"
                    f"Citation: `{_safe_code(t.get('citation') or 'None')}`"
                )


queued_q = st.session_state.pop("queued_prompt", None)
if queued_q:
    run_verification(queued_q, float(st.session_state.threshold_val))
    st.rerun()

tab_desk, tab_vault, tab_bench, tab_specs = st.tabs(
    [
        "INVESTIGATION DESK",
        "EVIDENCE VAULT",
        "BENCHMARK & TESTS",
        "SYSTEM SPECS",
    ]
)

with tab_desk:
    act_c1, act_c2, act_c3, act_c4 = st.columns([1.2, 1.1, 0.9, 1.0], gap="small")
    with act_c1:
        if not active_chunks:
            if st.button("LOAD SAMPLE CORPUS", key="act_sample_top", type="primary"):
                st.session_state.use_default_corpus = True
                st.rerun()
        else:
            st.markdown(
                f'<div class="hdr-tag" style="width:100%;justify-content:center;min-height:38px;">'
                f'{html.escape(active_label[:34])}{"..." if len(active_label) > 34 else ""}</div>',
                unsafe_allow_html=True,
            )
    with act_c2:
        if records:
            md_report = build_markdown_report(records, active_label)
            st.download_button(
                "EXPORT CASE REPORT",
                data=md_report,
                file_name="evidenceverify_case_report.md",
                mime="text/markdown",
                key="act_export_btn",
            )
        else:
            st.markdown(
                '<div class="hdr-tag" style="width:100%;justify-content:center;min-height:38px;opacity:0.55;">REPORT: EMPTY</div>',
                unsafe_allow_html=True,
            )
    with act_c3:
        if records:
            if st.button("CLEAR LOG", key="act_clear_btn"):
                st.session_state.audit_records = []
                st.session_state.latest_inspector = []
                st.rerun()
    with act_c4:
        if active_chunks:
            if st.button("UNLOAD SOURCE", key="act_unload_btn"):
                st.session_state.audit_records = []
                st.session_state.latest_inspector = []
                st.session_state.doc_chunks = []
                st.session_state.doc_title = ""
                st.session_state.use_default_corpus = False
                st.rerun()

    st.write("")
    desk_left, desk_right = st.columns([1.68, 1.0], gap="large")

    with desk_left:
        if not active_chunks:
            with st.container(border=True):
                st.markdown(
                    '<div class="panel-header">'
                    '<span class="panel-title">Evidence Intake</span>'
                    '<span class="panel-meta">STEP 01 // LOAD APPROVED SOURCES</span>'
                    '</div>',
                    unsafe_allow_html=True,
                )
                uploaded = st.file_uploader(
                    "Upload text-based PDF or TXT documents",
                    type=["pdf", "txt"],
                    accept_multiple_files=True,
                    key="doc_uploader",
                )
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
                                p_word = "page" if page_count == 1 else "pages"
                                names.append(f"{f.name} ({page_count} {p_word})")
                        except Exception as exc:
                            st.error(f"Could not read {f.name}: {exc}")

                    if extracted_chunks:
                        st.session_state.doc_chunks = extracted_chunks
                        st.session_state.doc_title = ", ".join(names)
                        st.rerun()
                    else:
                        st.warning(
                            "No readable text found. Scanned image PDFs are not supported; upload a text-based PDF or paste text."
                        )

                notes_input = st.text_area(
                    "Or paste reference text / notes",
                    height=120,
                    placeholder="Paste policy text, research excerpts, or lecture notes here...",
                    key="pasted_notes_area",
                )
                if st.button("INDEX PASTED TEXT", key="use_pasted_btn", type="primary"):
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
                                "Text is too short. Enter at least one sentence (20+ characters)."
                            )
                    else:
                        st.warning("Paste reference text before indexing.")

            st.markdown(
                '<div class="empty-box">'
                'NO EVIDENCE LOADED YET.<br/>'
                'Upload a PDF/TXT, paste reference text, or click <b>LOAD SAMPLE CORPUS</b> above to launch the forensic audit desk.'
                '</div>',
                unsafe_allow_html=True,
            )

        else:
            with st.form(key="verify_claim_form", clear_on_submit=True):
                st.markdown(
                    '<div class="panel-header">'
                    '<span class="panel-title">Submit Claim / Research Query</span>'
                    f'<span class="panel-meta">THRESHOLD &tau; = {st.session_state.threshold_val:.2f}</span>'
                    '</div>',
                    unsafe_allow_html=True,
                )
                claim_input = st.text_input(
                    "Claim or question",
                    placeholder="e.g., Solar power capacity only reached 18% of total renewable generation in 2026.",
                    label_visibility="collapsed",
                )
                submitted = st.form_submit_button("RUN FORENSIC AUDIT", type="primary")
                if submitted and claim_input.strip():
                    run_verification(
                        claim_input.strip(), float(st.session_state.threshold_val)
                    )
                    st.rerun()

            if not records:
                st.markdown(
                    '<div class="micro-lbl" style="margin-top:0.4rem;">Quick Verification Scenarios</div>',
                    unsafe_allow_html=True,
                )
                starter_list = (
                    [
                        {
                            "tag": "SCENARIO A // MULTI-PART SUPPORTED",
                            "query": "What percentage of renewable generation did solar power reach in 2026, and how much do HVDC transmission lines reduce power losses?",
                        },
                        {
                            "tag": "SCENARIO B // NUMERIC CONTRADICTION",
                            "query": "Solar power capacity only reached 18% of total renewable generation in 2026.",
                        },
                        {
                            "tag": "SCENARIO C // HALLUCINATION / ABSTENTION",
                            "query": "What is the nuclear fusion reactor power output in Antarctica?",
                        },
                    ]
                    if st.session_state.use_default_corpus
                    else generate_starter_questions(active_chunks)
                )
                for idx, sc in enumerate(starter_list):
                    label_txt = f"{sc['tag']}  —  {sc['query']}"
                    if st.button(label_txt, key=f"starter_sc_{idx}"):
                        st.session_state["queued_prompt"] = sc["query"]
                        st.rerun()
            else:
                for idx in range(len(records), 0, -1):
                    render_record_card(records[idx - 1], idx)

    with desk_right:
        with st.container(border=True):
            st.markdown(
                '<div class="panel-header">'
                '<span class="panel-title">Logic Gate Control</span>'
                '<span class="panel-meta">LIVE TUNING</span>'
                '</div>',
                unsafe_allow_html=True,
            )
            st.slider(
                "Min Heuristic Threshold (tau)",
                min_value=0.10,
                max_value=0.60,
                step=0.02,
                key="threshold_val",
                help="Minimum combined score required before accepting a retrieved chunk. Raise to trigger stricter abstention.",
            )
            if records:
                if st.button("RE-RUN LAST CLAIM AT CURRENT TAU", key="rerun_last_btn"):
                    st.session_state["queued_prompt"] = records[-1]["query"]
                    st.rerun()

        with st.container(border=True):
            st.markdown(
                '<div class="panel-header">'
                '<span class="panel-title">Evidence Inspector</span>'
                '<span class="panel-meta">TOP RANKED HITS</span>'
                '</div>',
                unsafe_allow_html=True,
            )
            inspected_list = st.session_state.latest_inspector
            if inspected_list:
                ins_html = []
                for item in inspected_list:
                    h_pct = _clamp_pct(item["heuristic_score"])
                    k_pct = _clamp_pct(item["keyword_overlap"])
                    r_pct = _clamp_pct(item["reliability"])
                    sem_bar = ""
                    if item.get("semantic_score") is not None:
                        s_pct = _clamp_pct(item["semantic_score"])
                        sem_bar = (
                            f'<div class="bar-wrap">'
                            f'<div class="bar-head"><span>Semantic</span><span>{item["semantic_score"]}</span></div>'
                            f'<div class="bar-track"><div class="bar-fill" style="width:{s_pct}%;"></div></div>'
                            f'</div>'
                        )
                    h_cls = (
                        "green"
                        if item["heuristic_score"] >= st.session_state.threshold_val
                        else "red"
                    )
                    ins_html.append(
                        f'<div class="ins-card">'
                        f'<div class="ins-id">{html.escape(item["chunk_id"])}</div>'
                        f'<div class="ins-snippet">{html.escape(item["text"])}</div>'
                        f'<div class="bar-wrap">'
                        f'<div class="bar-head"><span>Heuristic h(q,c)</span><span>{item["heuristic_score"]}</span></div>'
                        f'<div class="bar-track"><div class="bar-fill {h_cls}" style="width:{h_pct}%;"></div></div>'
                        f'</div>'
                        f'{sem_bar}'
                        f'<div class="bar-wrap">'
                        f'<div class="bar-head"><span>Keyword Overlap</span><span>{item["keyword_overlap"]}</span></div>'
                        f'<div class="bar-track"><div class="bar-fill amber" style="width:{k_pct}%;"></div></div>'
                        f'</div>'
                        f'<div class="bar-wrap">'
                        f'<div class="bar-head"><span>Source Trust</span><span>{item["reliability"]:.2f}</span></div>'
                        f'<div class="bar-track"><div class="bar-fill" style="width:{r_pct}%;"></div></div>'
                        f'</div>'
                        f'</div>'
                    )
                st.markdown("".join(ins_html), unsafe_allow_html=True)
            else:
                st.markdown(
                    '<div class="empty-box">Run a claim audit to inspect top-ranked FAISS chunks and exact score breakdowns here.</div>',
                    unsafe_allow_html=True,
                )

        with st.container(border=True):
            st.markdown(
                '<div class="panel-header">'
                '<span class="panel-title">Source Roster</span>'
                f'<span class="panel-meta">{len(source_roster)} FILE(S)</span>'
                '</div>',
                unsafe_allow_html=True,
            )
            if source_roster:
                rows_html = []
                for src in source_roster:
                    rel_pct = _clamp_pct(src["reliability"])
                    rel_cls = "green" if src["reliability"] >= 0.9 else "amber"
                    rows_html.append(
                        f'<div class="roster-row">'
                        f'<div class="roster-top">'
                        f'<span>{html.escape(src["source_file"])}</span>'
                        f'<span>{src["count"]} chk &middot; w={src["reliability"]:.2f}</span>'
                        f'</div>'
                        f'<div class="bar-track"><div class="bar-fill {rel_cls}" style="width:{rel_pct}%;"></div></div>'
                        f'</div>'
                    )
                st.markdown("".join(rows_html), unsafe_allow_html=True)
            else:
                st.markdown(
                    '<div class="empty-box">No sources registered yet.</div>',
                    unsafe_allow_html=True,
                )

        if records:
            with st.container(border=True):
                st.markdown(
                    '<div class="panel-header">'
                    '<span class="panel-title">Session Docket</span>'
                    f'<span class="panel-meta">{len(records)} LOGGED</span>'
                    '</div>',
                    unsafe_allow_html=True,
                )
                tr_items = []
                for idx, r in enumerate(records, start=1):
                    m = _status_meta(r["overall_status"])
                    short_q = html.escape(
                        r["query"][:38] + ("..." if len(r["query"]) > 38 else "")
                    )
                    tr_items.append(
                        f'<tr><td>#{idx:02d}</td><td>{short_q}</td>'
                        f'<td><span class="stamp {m["cls"]}" style="font-size:0.6rem;padding:1px 5px;">{m["label"][:7]}</span></td>'
                        f'<td>{r["latency_ms"]}ms</td></tr>'
                    )
                st.markdown(
                    f'<table class="log-table">'
                    f'<thead><tr><th>ID</th><th>Claim</th><th>Verdict</th><th>Time</th></tr></thead>'
                    f'<tbody>{"".join(tr_items)}</tbody></table>',
                    unsafe_allow_html=True,
                )

with tab_vault:
    if not active_chunks:
        st.markdown(
            '<div class="empty-box" style="margin-top:0.5rem;">Evidence Vault is empty. Load the Sample Corpus or upload a PDF/TXT inside <b>INVESTIGATION DESK</b> to inspect indexed chunks.</div>',
            unsafe_allow_html=True,
        )
    else:
        v_col1, v_col2, v_col3 = st.columns([1.4, 1.0, 0.9], gap="small")
        with v_col1:
            search_kw = st.text_input(
                "Filter chunks by keyword",
                placeholder="Search indexed evidence passages...",
                key="vault_search",
            )
        with v_col2:
            src_opts = ["All Sources"] + [s["source_file"] for s in source_roster]
            sel_src = st.selectbox("Source file", src_opts, key="vault_src")
        with v_col3:
            sel_trust = st.selectbox(
                "Reliability filter",
                ["All Weights", "High (>= 0.90)", "Standard (< 0.90)"],
                key="vault_trust",
            )

        filtered = active_chunks
        if sel_src != "All Sources":
            filtered = [c for c in filtered if c.source_file == sel_src]
        if sel_trust == "High (>= 0.90)":
            filtered = [c for c in filtered if float(c.reliability_weight) >= 0.90]
        elif sel_trust == "Standard (< 0.90)":
            filtered = [c for c in filtered if float(c.reliability_weight) < 0.90]
        if search_kw.strip():
            needle = search_kw.strip().lower()
            filtered = [
                c
                for c in filtered
                if needle in c.text.lower() or needle in c.chunk_id.lower()
            ]

        vl, vr = st.columns([1.75, 1.0], gap="large")
        with vl:
            st.markdown(
                f'<div class="micro-lbl">Showing {min(len(filtered), 40)} of {len(filtered)} matching chunk(s)</div>',
                unsafe_allow_html=True,
            )
            if not filtered:
                st.markdown(
                    '<div class="empty-box">No chunks matched your current filter.</div>',
                    unsafe_allow_html=True,
                )
            else:
                v_cards = []
                for c in filtered[:40]:
                    w = float(c.reliability_weight)
                    w_cls = "supported" if w >= 0.9 else "partial"
                    w_lbl = "OFFICIAL" if w >= 0.9 else "STANDARD"
                    v_cards.append(
                        f'<div class="vault-card">'
                        f'<div class="vault-top">'
                        f'<span class="vault-id">{html.escape(c.chunk_id)}</span>'
                        f'<span class="stamp {w_cls}">{w_lbl} &middot; {w:.2f}</span>'
                        f'</div>'
                        f'<div class="vault-text">{html.escape(c.text)}</div>'
                        f'</div>'
                    )
                st.markdown("".join(v_cards), unsafe_allow_html=True)

        with vr:
            with st.container(border=True):
                st.markdown(
                    '<div class="panel-header">'
                    '<span class="panel-title">Corpus Term Profile</span>'
                    '<span class="panel-meta">TOP 8 TERMS</span>'
                    '</div>',
                    unsafe_allow_html=True,
                )
                kw_pairs = extract_top_keywords(active_chunks, top_n=8)
                if kw_pairs:
                    max_cnt = kw_pairs[0][1] or 1
                    bars = []
                    for term, cnt in kw_pairs:
                        pct = int(round((cnt / max_cnt) * 100))
                        bars.append(
                            f'<div class="bar-wrap">'
                            f'<div class="bar-head"><span>{html.escape(term)}</span><span>{cnt}</span></div>'
                            f'<div class="bar-track"><div class="bar-fill amber" style="width:{pct}%;"></div></div>'
                            f'</div>'
                        )
                    st.markdown("".join(bars), unsafe_allow_html=True)
                else:
                    st.markdown(
                        '<div class="empty-box">Insufficient text for term extraction.</div>',
                        unsafe_allow_html=True,
                    )

with tab_bench:
    res_file = BASE_DIR / "evaluation_results.json"
    img_file = BASE_DIR / "evaluation_chart.png"
    queries_file = BASE_DIR / "data" / "test_queries.json"

    if res_file.exists():
        try:
            data = json.loads(res_file.read_text(encoding="utf-8"))
            ours = data.get("Verification Agent (Ours)", {})
            base = data.get("Single-Pass Baseline", {})

            acc_o = float(ours.get("Verdict Accuracy (%)", 100.0))
            acc_b = float(base.get("Verdict Accuracy (%)", 66.7))
            cov_o = float(ours.get("Evidence Coverage (%)", 100.0))
            cov_b = float(base.get("Evidence Coverage (%)", 75.0))
            hal_o = float(ours.get("Hallucination Rate (%)", 0.0))
            hal_b = float(base.get("Hallucination Rate (%)", 100.0))
            lat_o = float(ours.get("Avg Latency (ms)", 0.0))
            lat_b = float(base.get("Avg Latency (ms)", 0.0))

            st.markdown(
                f'<div class="kpi-grid">'
                f'<div class="kpi-card ok"><div class="kpi-label">Verdict Accuracy</div>'
                f'<div class="kpi-val">{acc_o:.1f}%</div>'
                f'<div class="kpi-meta">vs {acc_b:.1f}% baseline ({acc_o - acc_b:+.1f}%)</div></div>'
                f'<div class="kpi-card ok"><div class="kpi-label">Evidence Coverage</div>'
                f'<div class="kpi-val">{cov_o:.1f}%</div>'
                f'<div class="kpi-meta">vs {cov_b:.1f}% baseline ({cov_o - cov_b:+.1f}%)</div></div>'
                f'<div class="kpi-card ok"><div class="kpi-label">Hallucination Rate</div>'
                f'<div class="kpi-val">{hal_o:.1f}%</div>'
                f'<div class="kpi-meta">vs {hal_b:.1f}% baseline ({hal_o - hal_b:+.1f}%)</div></div>'
                f'<div class="kpi-card warn"><div class="kpi-label">Avg Latency</div>'
                f'<div class="kpi-val">{lat_o:.2f} ms</div>'
                f'<div class="kpi-meta">vs {lat_b:.2f} ms baseline</div></div>'
                f'</div>',
                unsafe_allow_html=True,
            )

            bc1, bc2 = st.columns([1.05, 1.15], gap="large")
            with bc1:
                with st.container(border=True):
                    st.markdown(
                        '<div class="panel-header">'
                        '<span class="panel-title">Metric Breakdown</span>'
                        '<span class="panel-meta">BASELINE VS AGENT</span>'
                        '</div>',
                        unsafe_allow_html=True,
                    )
                    pairs = [
                        ("Verdict Accuracy (%)", acc_b, acc_o, "green"),
                        ("Evidence Coverage (%)", cov_b, cov_o, "green"),
                        ("Hallucination Rate (%)", hal_b, hal_o, "red"),
                    ]
                    comp_html = []
                    for label, b_val, o_val, o_cls in pairs:
                        b_w = int(max(0, min(100, round(b_val))))
                        o_w = int(max(0, min(100, round(o_val))))
                        comp_html.append(
                            f'<div style="margin-bottom:0.85rem;">'
                            f'<div class="micro-lbl" style="margin:0 0 4px 0;color:#DCE5F2;">{label}</div>'
                            f'<div class="bar-wrap">'
                            f'<div class="bar-head"><span>Single-Pass Baseline</span><span>{b_val:.1f}%</span></div>'
                            f'<div class="bar-track"><div class="bar-fill slate" style="width:{b_w}%;"></div></div>'
                            f'</div>'
                            f'<div class="bar-wrap">'
                            f'<div class="bar-head"><span>Verification Agent (Ours)</span><span>{o_val:.1f}%</span></div>'
                            f'<div class="bar-track"><div class="bar-fill {o_cls}" style="width:{o_w}%;"></div></div>'
                            f'</div>'
                            f'</div>'
                        )
                    st.markdown("".join(comp_html), unsafe_allow_html=True)

            with bc2:
                with st.container(border=True):
                    st.markdown(
                        '<div class="panel-header">'
                        '<span class="panel-title">Generated Evaluation Chart</span>'
                        '<span class="panel-meta">evaluation_chart.png</span>'
                        '</div>',
                        unsafe_allow_html=True,
                    )
                    if img_file.exists():
                        st.markdown('<div class="chart-frame">', unsafe_allow_html=True)
                        st.image(str(img_file), use_container_width=True)
                        st.markdown("</div>", unsafe_allow_html=True)
                    else:
                        st.info("evaluation_chart.png not found. Run `py src/evaluate.py` to generate it.")
        except Exception as exc:
            st.error(f"Could not parse evaluation_results.json: {exc}")
    else:
        st.info("evaluation_results.json not found.")

    if queries_file.exists():
        with st.expander("Inspect Benchmark Test Suite (data/test_queries.json)"):
            try:
                raw_q = json.loads(queries_file.read_text(encoding="utf-8"))
                if isinstance(raw_q, list) and raw_q:
                    rows = []
                    for idx, item in enumerate(raw_q, start=1):
                        if isinstance(item, dict):
                            q_txt = str(
                                item.get("query")
                                or item.get("question")
                                or item.get("claim")
                                or item
                            )
                            exp_txt = str(
                                item.get("expected_status")
                                or item.get("expected")
                                or item.get("label")
                                or "-"
                            )
                            cat_txt = str(
                                item.get("category") or item.get("type") or "-"
                            )
                            rows.append(
                                f'<tr><td>{idx:02d}</td><td>{html.escape(cat_txt)}</td>'
                                f'<td>{html.escape(q_txt)}</td>'
                                f'<td><code>{html.escape(exp_txt)}</code></td></tr>'
                            )
                    if rows:
                        st.markdown(
                            f'<table class="log-table">'
                            f'<thead><tr><th>#</th><th>Type</th><th>Query / Claim</th><th>Expected</th></tr></thead>'
                            f'<tbody>{"".join(rows)}</tbody></table>',
                            unsafe_allow_html=True,
                        )
                    else:
                        st.json(raw_q)
                else:
                    st.json(raw_q)
            except Exception as exc:
                st.error(f"Could not read test_queries.json: {exc}")

with tab_specs:
    sc1, sc2 = st.columns([1, 1], gap="large")
    with sc1:
        st.markdown(
            '<div class="spec-card">'
            '<div class="spec-head">01 // PEAS Agent Architecture (src/agent.py)</div>'
            '<div class="spec-body">'
            '<b>Performance Measure:</b> 100% citation accuracy, 0% hallucination rate, accurate contradiction detection.<br/><br/>'
            '<b>Environment:</b> Static, partially observable local document corpus (<code>data/corpus/</code>) with mixed source reliability.<br/><br/>'
            '<b>Actuators:</b> Compound query decomposer, structured verdicts (<code>FULLY_SUPPORTED</code>, <code>CONTAINS_CONTRADICTIONS</code>, <code>INSUFFICIENT_EVIDENCE</code>), inline citations, and audit flags.<br/><br/>'
            '<b>Sensors:</b> User query parser and FAISS-backed <code>HeuristicEvidenceRetriever</code>.'
            '</div></div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="spec-card">'
            '<div class="spec-head">03 // Deterministic Logic Rules (src/verifier.py)</div>'
            '<div class="spec-body">'
            '&bull; Enforces minimum heuristic threshold (<code>&tau;</code>) before accepting evidence.<br/>'
            '&bull; Applies authoritative source precedence (<code>official_</code> / <code>study_</code> = <code>1.00</code>).<br/>'
            '&bull; Detects numeric/percentage conflicts across retrieved passages and claims.<br/>'
            '&bull; Triggers negation and antonym contradiction rules with explicit abstention.'
            '</div></div>',
            unsafe_allow_html=True,
        )

    with sc2:
        st.markdown(
            '<div class="spec-card">'
            '<div class="spec-head">02 // Heuristic Search Ranking (src/search.py)</div>'
            '<div class="spec-body">'
            'Indexes L2-normalized TF-IDF vectors in <code>faiss.IndexFlatIP</code> and re-ranks candidates using a multi-factor heuristic:'
            '<div class="formula-box">h(q, c) = 0.50 &middot; Semantic + 0.30 &middot; Keyword + 0.20 &middot; Reliability</div>'
            'Balances dense cosine match, lexical overlap, and source authority to demote low-trust snippets.'
            '</div></div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="spec-card">'
            '<div class="spec-head">04 // Execution &amp; Verification Commands</div>'
            '<div class="spec-body">'
            'Run offline locally with zero external LLM API calls:'
            '<div class="formula-box">'
            'py -m streamlit run app.py<br/>'
            'py main.py<br/>'
            'py src/evaluate.py<br/>'
            'py -m pytest -v'
            '</div>'
            'Core modules: <code>src/ingest.py</code>, <code>src/search.py</code>, <code>src/verifier.py</code>, <code>src/agent.py</code>, <code>src/baseline.py</code>, <code>src/evaluate.py</code>.'
            '</div></div>',
            unsafe_allow_html=True,
        )
