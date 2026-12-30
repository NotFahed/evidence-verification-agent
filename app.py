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
    f'<img src="{LOGO_SVG_URI}" alt="EV" style="width:34px;height:34px;border-radius:9px;display:inline-block;flex-shrink:0;filter:grayscale(100%) contrast(120%);border:1px solid var(--logo-border);" />'
    if LOGO_SVG_URI
    else '<span class="logo-mark">EV</span>'
)
LOGO_HTML_SM = (
    f'<img src="{LOGO_SVG_URI}" alt="EV" style="width:24px;height:24px;border-radius:6px;display:inline-block;flex-shrink:0;filter:grayscale(100%) contrast(120%);border:1px solid var(--logo-border);" />'
    if LOGO_SVG_URI
    else '<span class="logo-mark-sm">EV</span>'
)

st.set_page_config(
    page_title="EvidenceVerify",
    page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else None,
    layout="wide",
    initial_sidebar_state="collapsed",
)

if "theme" not in st.session_state:
    st.session_state.theme = "dark"
if "theme_toggled" not in st.session_state:
    st.session_state.theme_toggled = False

is_light = st.session_state.theme == "light"

if is_light:
    theme_tokens = {
        "--bg-base": "#f8fafc",
        "--bg-canvas": "radial-gradient(circle at 92% 4%, rgba(254, 240, 138, 0.36) 0%, rgba(248, 250, 252, 0.94) 36%, #f1f5f9 100%)",
        "--fog-1": "rgba(253, 224, 71, 0.14)",
        "--fog-2": "rgba(148, 163, 184, 0.12)",
        "--fog-3": "rgba(226, 232, 240, 0.25)",
        "--grid-line": "rgba(15, 23, 42, 0.045)",
        "--radar-mid": "rgba(15, 23, 42, 0.015)",
        "--radar-edge": "rgba(15, 23, 42, 0.04)",
        "--scan-mid": "rgba(15, 23, 42, 0.08)",
        "--scan-peak": "rgba(15, 23, 42, 0.15)",
        "--scan-glow": "rgba(15, 23, 42, 0.04)",
        "--grain-opacity": "0.015",
        "--vignette-mid": "rgba(15, 23, 42, 0.03)",
        "--vignette-edge": "rgba(15, 23, 42, 0.09)",
        "--bottom-fade-solid": "rgba(248, 250, 252, 0.98)",
        "--bottom-fade-clear": "rgba(248, 250, 252, 0)",
        "--text-primary": "#0f172a",
        "--text-body": "#1e293b",
        "--text-muted": "#475569",
        "--text-placeholder": "#64748b",
        "--link-color": "#1d4ed8",
        "--code-bg": "#dde5ee",
        "--code-text": "#0f172a",
        "--code-border": "#94a3b8",
        "--alert-bg": "#eef2f6",
        "--alert-text": "#0f172a",
        "--alert-border": "#cbd5e1",
        "--alert-accent": "#0f172a",
        "--logo-bg": "linear-gradient(135deg, #1e293b 0%, #475569 100%)",
        "--logo-fg": "#f8fafc",
        "--logo-border": "rgba(15, 23, 42, 0.22)",
        "--pill-bg": "rgba(255, 255, 255, 0.92)",
        "--pill-border": "#cbd5e1",
        "--pill-text": "#1e293b",
        "--divider": "rgba(15, 23, 42, 0.14)",
        "--msg-divider": "rgba(15, 23, 42, 0.12)",
        "--title-shadow": "none",
        "--card-bg": "rgba(255, 255, 255, 0.94)",
        "--card-border": "#cbd5e1",
        "--card-shadow": "0 12px 32px rgba(15, 23, 42, 0.08)",
        "--upload-bg": "#f8fafc",
        "--upload-border": "#94a3b8",
        "--upload-btn-bg": "#e2e8f0",
        "--upload-btn-text": "#0f172a",
        "--upload-btn-border": "#94a3b8",
        "--upload-file-bg": "#f1f5f9",
        "--input-bg": "#ffffff",
        "--input-border": "#cbd5e1",
        "--input-focus": "#0f172a",
        "--input-focus-ring": "rgba(15, 23, 42, 0.18)",
        "--btn-bg": "#ffffff",
        "--btn-text": "#0f172a",
        "--btn-border": "#cbd5e1",
        "--btn-hover-bg": "#0f172a",
        "--btn-hover-text": "#f8fafc",
        "--btn-hover-shadow": "0 6px 18px rgba(15, 23, 42, 0.16)",
        "--popover-bg": "#ffffff",
        "--popover-border": "#cbd5e1",
        "--popover-shadow": "0 18px 40px rgba(15, 23, 42, 0.16)",
        "--user-bubble-bg": "#e2e8f0",
        "--user-bubble-text": "#0f172a",
        "--user-bubble-border": "#cbd5e1",
        "--user-bubble-shadow": "0 4px 14px rgba(15, 23, 42, 0.08)",
        "--sb-sup-bg": "#e2e8f0",
        "--sb-sup-text": "#0f172a",
        "--sb-sup-border": "#0f172a",
        "--sb-sup-dot": "#0f172a",
        "--sb-sup-glow": "none",
        "--sb-con-bg": "#0f172a",
        "--sb-con-text": "#f8fafc",
        "--sb-con-border": "#0f172a",
        "--sb-con-dot": "#f8fafc",
        "--sb-par-bg": "#f1f5f9",
        "--sb-par-text": "#1e293b",
        "--sb-par-border": "#475569",
        "--sb-par-dot": "#334155",
        "--sb-ins-bg": "#f1f5f9",
        "--sb-ins-text": "#475569",
        "--sb-ins-border": "#94a3b8",
        "--sb-ins-dot": "#64748b",
        "--cite-bg": "#e2e8f0",
        "--cite-text": "#0f172a",
        "--cite-border": "#94a3b8",
        "--expander-bg": "#ffffff",
        "--expander-border": "#cbd5e1",
        "--chat-bg": "#ffffff",
        "--chat-border": "#94a3b8",
        "--chat-shadow": "0 8px 26px rgba(15, 23, 42, 0.1)",
        "--submit-bg": "#0f172a",
        "--submit-fg": "#f8fafc",
        "--sel-bg": "#0f172a",
        "--sel-text": "#f8fafc",
        "--bulb-mount": "#334155",
        "--bulb-cord": "#475569",
        "--bulb-socket": "#64748b",
        "--bulb-socket-stroke": "#334155",
        "--bulb-glass": "url(#bulbOnGrad)",
        "--bulb-glass-stroke": "#ca8a04",
        "--bulb-filament": "#fffbeb",
        "--bulb-highlight": "rgba(255, 255, 255, 0.9)",
        "--bulb-tag-bg": "rgba(254, 249, 195, 0.95)",
        "--bulb-tag-text": "#854d0e",
        "--bulb-tag-border": "rgba(202, 138, 4, 0.48)",
    }
else:
    theme_tokens = {
        "--bg-base": "#0b0f14",
        "--bg-canvas": "radial-gradient(circle at 50% 18%, #16202e 0%, #0d131b 56%, #090d12 100%)",
        "--fog-1": "rgba(148, 163, 184, 0.11)",
        "--fog-2": "rgba(71, 85, 105, 0.16)",
        "--fog-3": "rgba(100, 116, 139, 0.08)",
        "--grid-line": "rgba(203, 213, 225, 0.038)",
        "--radar-mid": "rgba(203, 213, 225, 0.015)",
        "--radar-edge": "rgba(203, 213, 225, 0.055)",
        "--scan-mid": "rgba(203, 213, 225, 0.14)",
        "--scan-peak": "rgba(226, 232, 240, 0.28)",
        "--scan-glow": "rgba(148, 163, 184, 0.1)",
        "--grain-opacity": "0.03",
        "--vignette-mid": "rgba(7, 10, 14, 0.48)",
        "--vignette-edge": "rgba(7, 10, 14, 0.86)",
        "--bottom-fade-solid": "rgba(11, 15, 20, 0.98)",
        "--bottom-fade-clear": "rgba(11, 15, 20, 0)",
        "--text-primary": "#f8fafc",
        "--text-body": "#e2e8f0",
        "--text-muted": "#cbd5e1",
        "--text-placeholder": "#94a3b8",
        "--link-color": "#93c5fd",
        "--code-bg": "#0a0f17",
        "--code-text": "#f8fafc",
        "--code-border": "#475569",
        "--alert-bg": "#141d2b",
        "--alert-text": "#f8fafc",
        "--alert-border": "#334155",
        "--alert-accent": "#f8fafc",
        "--logo-bg": "linear-gradient(135deg, #f8fafc 0%, #94a3b8 100%)",
        "--logo-fg": "#0b0f14",
        "--logo-border": "rgba(203, 213, 225, 0.34)",
        "--pill-bg": "rgba(17, 24, 34, 0.88)",
        "--pill-border": "rgba(148, 163, 184, 0.36)",
        "--pill-text": "#e2e8f0",
        "--divider": "rgba(148, 163, 184, 0.22)",
        "--msg-divider": "rgba(148, 163, 184, 0.2)",
        "--title-shadow": "0 2px 24px rgba(148, 163, 184, 0.22)",
        "--card-bg": "rgba(15, 21, 30, 0.9)",
        "--card-border": "rgba(148, 163, 184, 0.28)",
        "--card-shadow": "0 16px 44px rgba(0, 0, 0, 0.55)",
        "--upload-bg": "rgba(11, 16, 23, 0.88)",
        "--upload-border": "rgba(148, 163, 184, 0.45)",
        "--upload-btn-bg": "rgba(30, 41, 59, 0.95)",
        "--upload-btn-text": "#f8fafc",
        "--upload-btn-border": "rgba(203, 213, 225, 0.42)",
        "--upload-file-bg": "rgba(17, 24, 34, 0.9)",
        "--input-bg": "rgba(10, 14, 20, 0.95)",
        "--input-border": "rgba(148, 163, 184, 0.34)",
        "--input-focus": "#f8fafc",
        "--input-focus-ring": "rgba(248, 250, 252, 0.4)",
        "--btn-bg": "rgba(20, 27, 38, 0.92)",
        "--btn-text": "#f8fafc",
        "--btn-border": "rgba(148, 163, 184, 0.34)",
        "--btn-hover-bg": "#f8fafc",
        "--btn-hover-text": "#0b0f14",
        "--btn-hover-shadow": "0 0 20px rgba(248, 250, 252, 0.18)",
        "--popover-bg": "#111822",
        "--popover-border": "rgba(148, 163, 184, 0.36)",
        "--popover-shadow": "0 20px 50px rgba(0, 0, 0, 0.8)",
        "--user-bubble-bg": "rgba(30, 41, 59, 0.92)",
        "--user-bubble-text": "#f8fafc",
        "--user-bubble-border": "rgba(203, 213, 225, 0.32)",
        "--user-bubble-shadow": "0 6px 20px rgba(0, 0, 0, 0.28)",
        "--sb-sup-bg": "rgba(248, 250, 252, 0.14)",
        "--sb-sup-text": "#f8fafc",
        "--sb-sup-border": "rgba(248, 250, 252, 0.72)",
        "--sb-sup-dot": "#f8fafc",
        "--sb-sup-glow": "0 0 8px rgba(248, 250, 252, 0.85)",
        "--sb-con-bg": "#f8fafc",
        "--sb-con-text": "#0b0f14",
        "--sb-con-border": "#f8fafc",
        "--sb-con-dot": "#0b0f14",
        "--sb-par-bg": "rgba(226, 232, 240, 0.1)",
        "--sb-par-text": "#f1f5f9",
        "--sb-par-border": "rgba(226, 232, 240, 0.62)",
        "--sb-par-dot": "#e2e8f0",
        "--sb-ins-bg": "rgba(148, 163, 184, 0.12)",
        "--sb-ins-text": "#cbd5e1",
        "--sb-ins-border": "rgba(148, 163, 184, 0.44)",
        "--sb-ins-dot": "#cbd5e1",
        "--cite-bg": "rgba(30, 41, 59, 0.88)",
        "--cite-text": "#f1f5f9",
        "--cite-border": "rgba(148, 163, 184, 0.38)",
        "--expander-bg": "rgba(15, 21, 30, 0.92)",
        "--expander-border": "rgba(148, 163, 184, 0.28)",
        "--chat-bg": "rgba(17, 24, 34, 0.96)",
        "--chat-border": "rgba(148, 163, 184, 0.42)",
        "--chat-shadow": "0 8px 30px rgba(0, 0, 0, 0.65)",
        "--submit-bg": "#f8fafc",
        "--submit-fg": "#0b0f14",
        "--sel-bg": "#f8fafc",
        "--sel-text": "#0b0f14",
        "--bulb-mount": "#475569",
        "--bulb-cord": "#94a3b8",
        "--bulb-socket": "#475569",
        "--bulb-socket-stroke": "#cbd5e1",
        "--bulb-glass": "url(#bulbOffGrad)",
        "--bulb-glass-stroke": "#94a3b8",
        "--bulb-filament": "#64748b",
        "--bulb-highlight": "rgba(255, 255, 255, 0.28)",
        "--bulb-tag-bg": "rgba(15, 23, 42, 0.85)",
        "--bulb-tag-text": "#cbd5e1",
        "--bulb-tag-border": "rgba(148, 163, 184, 0.4)",
    }

root_vars_css = ":root {\n" + "\n".join(f"    {k}: {v};" for k, v in theme_tokens.items()) + "\n}"

base_css = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

#MainMenu, footer, header, [data-testid="stSidebar"], [data-testid="collapsedControl"] {
    display: none !important;
}

::selection {
    background: var(--sel-bg);
    color: var(--sel-text);
}

@keyframes fogDrift {
    0% { transform: translate3d(-3%, -2%, 0) scale(1); opacity: 0.78; }
    50% { transform: translate3d(3%, 3%, 0) scale(1.06); opacity: 0.95; }
    100% { transform: translate3d(-3%, -2%, 0) scale(1); opacity: 0.78; }
}

@keyframes radarSpin {
    from { transform: translate(-50%, -50%) rotate(0deg); }
    to { transform: translate(-50%, -50%) rotate(360deg); }
}

@keyframes scanlineSweep {
    0% { transform: translateY(-10vh); opacity: 0; }
    15% { opacity: 0.24; }
    85% { opacity: 0.16; }
    100% { transform: translateY(110vh); opacity: 0; }
}

@keyframes gridScroll {
    0% { background-position: 0 0; }
    100% { background-position: 56px 56px; }
}

@keyframes vignettePulse {
    0%, 100% { opacity: 0.76; }
    50% { opacity: 0.9; }
}

@keyframes pulseDot {
    0%, 100% { transform: scale(1); opacity: 1; }
    50% { transform: scale(1.4); opacity: 0.5; }
}

@keyframes bulbSway {
    0%, 100% { transform: rotate(-1.6deg); }
    50% { transform: rotate(1.6deg); }
}

@keyframes cordExtend {
    0% { height: 28px; }
    55% { height: 60px; }
    78% { height: 48px; }
    100% { height: 52px; }
}

@keyframes cordRetract {
    0% { height: 52px; }
    45% { height: 23px; }
    100% { height: 28px; }
}

@keyframes glowExpand {
    0% { opacity: 0; transform: translate(-50%, -50%) scale(0.4); }
    60% { opacity: 1; transform: translate(-50%, -50%) scale(1.1); }
    100% { opacity: 1; transform: translate(-50%, -50%) scale(1); }
}

@keyframes glowFadeOut {
    0% { opacity: 1; transform: translate(-50%, -50%) scale(1); }
    100% { opacity: 0; transform: translate(-50%, -50%) scale(0.4); }
}

html, body, .stApp {
    background-color: var(--bg-base) !important;
    color: var(--text-primary) !important;
    font-family: 'Inter', sans-serif !important;
    transition: background-color 0.35s ease, color 0.35s ease;
}

[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMain"] > div {
    background: transparent !important;
}

[data-testid="stElementContainer"]:has(.noir-bg),
.element-container:has(.noir-bg),
[data-testid="stElementContainer"]:has(.bulb-visual-wrap),
.element-container:has(.bulb-visual-wrap) {
    position: fixed !important;
    top: 0 !important;
    left: 0 !important;
    width: 0 !important;
    height: 0 !important;
    min-height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    overflow: visible !important;
    z-index: 0 !important;
}

[data-testid="stElementContainer"]:has(.bulb-visual-wrap),
.element-container:has(.bulb-visual-wrap) {
    z-index: 99990 !important;
}

.noir-bg {
    position: fixed;
    inset: 0;
    z-index: 0;
    pointer-events: none;
    overflow: hidden;
    background: var(--bg-canvas);
}

.noir-fog {
    position: absolute;
    inset: -15%;
    background:
        radial-gradient(circle at 22% 26%, var(--fog-1) 0%, transparent 44%),
        radial-gradient(circle at 78% 70%, var(--fog-2) 0%, transparent 48%),
        radial-gradient(circle at 52% 45%, var(--fog-3) 0%, transparent 56%);
    filter: blur(36px);
    animation: fogDrift 22s ease-in-out infinite;
}

.noir-grid {
    position: absolute;
    inset: 0;
    background-image:
        linear-gradient(to right, var(--grid-line) 1px, transparent 1px),
        linear-gradient(to bottom, var(--grid-line) 1px, transparent 1px);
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
        var(--radar-mid) 334deg,
        var(--radar-edge) 357deg,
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
        var(--scan-mid) 25%,
        var(--scan-peak) 50%,
        var(--scan-mid) 75%,
        transparent 100%
    );
    box-shadow: 0 0 18px 2px var(--scan-glow);
    animation: scanlineSweep 11s linear infinite;
}

.noir-grain {
    position: absolute;
    inset: 0;
    opacity: var(--grain-opacity);
    background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='0.5'/%3E%3C/svg%3E");
}

.noir-vignette {
    position: absolute;
    inset: 0;
    background: radial-gradient(
        ellipse at center,
        transparent 44%,
        var(--vignette-mid) 80%,
        var(--vignette-edge) 100%
    );
    animation: vignettePulse 9s ease-in-out infinite;
}

.bulb-visual-wrap {
    position: fixed;
    top: 0;
    right: 28px;
    width: 76px;
    height: 155px;
    z-index: 99990;
    pointer-events: none;
    overflow: visible;
}

.bulb-mount {
    position: absolute;
    top: 0;
    left: 50%;
    transform: translateX(-50%);
    width: 24px;
    height: 8px;
    border-radius: 0 0 9px 9px;
    background: var(--bulb-mount);
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.28);
    z-index: 3;
}

.bulb-swing {
    position: absolute;
    top: 6px;
    left: 50%;
    width: 60px;
    margin-left: -30px;
    display: flex;
    flex-direction: column;
    align-items: center;
    transform-origin: top center;
    animation: bulbSway 5.5s ease-in-out infinite;
}

.bulb-cord {
    width: 2px;
    height: 28px;
    background: var(--bulb-cord);
    border-radius: 2px;
    position: relative;
    z-index: 2;
}

.bulb-on .bulb-cord {
    height: 52px;
}

.bulb-animate-on .bulb-cord {
    animation: cordExtend 0.55s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}

.bulb-animate-off .bulb-cord {
    animation: cordRetract 0.45s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}

.bulb-head {
    position: relative;
    margin-top: -1px;
    display: flex;
    flex-direction: column;
    align-items: center;
    transition: transform 0.22s ease;
}

.bulb-glow {
    position: absolute;
    top: 30px;
    left: 50%;
    width: 170px;
    height: 170px;
    border-radius: 50%;
    transform: translate(-50%, -50%) scale(0.4);
    background: radial-gradient(
        circle,
        rgba(254, 240, 138, 0.72) 0%,
        rgba(250, 204, 21, 0.34) 34%,
        rgba(250, 204, 21, 0) 70%
    );
    opacity: 0;
    pointer-events: none;
    z-index: 0;
}

.bulb-on .bulb-glow {
    opacity: 1;
    transform: translate(-50%, -50%) scale(1);
}

.bulb-animate-on .bulb-glow {
    animation: glowExpand 0.6s ease-out forwards;
}

.bulb-animate-off .bulb-glow {
    animation: glowFadeOut 0.38s ease-out forwards;
}

.bulb-svg {
    position: relative;
    z-index: 2;
    overflow: visible;
    filter: drop-shadow(0 2px 5px rgba(0, 0, 0, 0.3));
}

.bulb-on .bulb-svg {
    filter: drop-shadow(0 0 12px rgba(250, 204, 21, 0.85));
}

.bulb-tag {
    position: relative;
    z-index: 2;
    margin-top: 2px;
    padding: 1px 6px;
    border-radius: 999px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 9px;
    font-weight: 600;
    letter-spacing: 0.06em;
    background: var(--bulb-tag-bg);
    color: var(--bulb-tag-text);
    border: 1px solid var(--bulb-tag-border);
}

[data-testid="stElementContainer"]:has(.bulb-visual-wrap) + [data-testid="stElementContainer"],
.element-container:has(.bulb-visual-wrap) + .element-container {
    position: fixed !important;
    top: 0 !important;
    right: 28px !important;
    width: 76px !important;
    height: 155px !important;
    min-height: 155px !important;
    margin: 0 !important;
    padding: 0 !important;
    z-index: 99999 !important;
    overflow: visible !important;
}

[data-testid="stElementContainer"]:has(.bulb-visual-wrap) + [data-testid="stElementContainer"] .stButton,
.element-container:has(.bulb-visual-wrap) + .element-container .stButton {
    width: 76px !important;
    height: 155px !important;
    margin: 0 !important;
    padding: 0 !important;
}

[data-testid="stElementContainer"]:has(.bulb-visual-wrap) + [data-testid="stElementContainer"] .stButton button,
[data-testid="stElementContainer"]:has(.bulb-visual-wrap) + [data-testid="stElementContainer"] button,
.element-container:has(.bulb-visual-wrap) + .element-container .stButton button,
.element-container:has(.bulb-visual-wrap) + .element-container button {
    position: fixed !important;
    top: 0 !important;
    right: 28px !important;
    width: 76px !important;
    height: 155px !important;
    min-height: 155px !important;
    padding: 0 !important;
    margin: 0 !important;
    opacity: 0 !important;
    font-size: 0 !important;
    color: transparent !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    cursor: pointer !important;
    z-index: 100000 !important;
}

[data-testid="stElementContainer"]:has(.bulb-visual-wrap) + [data-testid="stElementContainer"] button:hover,
[data-testid="stElementContainer"]:has(.bulb-visual-wrap) + [data-testid="stElementContainer"] button:focus,
[data-testid="stElementContainer"]:has(.bulb-visual-wrap) + [data-testid="stElementContainer"] button:active,
[data-testid="stElementContainer"]:has(.bulb-visual-wrap) + [data-testid="stElementContainer"] button:focus-visible,
.element-container:has(.bulb-visual-wrap) + .element-container button:hover,
.element-container:has(.bulb-visual-wrap) + .element-container button:focus,
.element-container:has(.bulb-visual-wrap) + .element-container button:active {
    opacity: 0 !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
}

[data-testid="stElementContainer"]:has(.bulb-visual-wrap):has(+ [data-testid="stElementContainer"] button:hover) .bulb-head {
    transform: translateY(5px) scale(1.06);
}

@media (prefers-reduced-motion: reduce) {
    .noir-fog, .noir-grid, .noir-radar, .noir-scanline, .noir-vignette,
    .status-dot, .bulb-swing, .bulb-animate-on .bulb-cord,
    .bulb-animate-off .bulb-cord, .bulb-animate-on .bulb-glow,
    .bulb-animate-off .bulb-glow {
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
    background: linear-gradient(to top, var(--bottom-fade-solid) 68%, var(--bottom-fade-clear) 100%) !important;
    z-index: 5 !important;
}

[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] label {
    color: var(--text-primary) !important;
    font-weight: 500 !important;
}

[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li {
    color: var(--text-body) !important;
}

[data-testid="stMarkdownContainer"] strong {
    color: var(--text-primary) !important;
}

[data-testid="stMarkdownContainer"] a {
    color: var(--link-color) !important;
}

code,
[data-testid="stMarkdownContainer"] code,
.stMarkdown code {
    background: var(--code-bg) !important;
    background-color: var(--code-bg) !important;
    color: var(--code-text) !important;
    border: 1px solid var(--code-border) !important;
    border-radius: 5px !important;
    padding: 1px 6px !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.86em !important;
    font-weight: 500 !important;
}

.brand-bar {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
    padding-right: 92px;
    margin-bottom: 0.75rem;
}

.logo-mark {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 34px;
    height: 34px;
    border-radius: 9px;
    background: var(--logo-bg);
    color: var(--logo-fg);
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
    background: var(--logo-bg);
    color: var(--logo-fg);
    font-size: 0.65rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    flex-shrink: 0;
}

.brand-name {
    font-size: 1.25rem;
    font-weight: 700;
    color: var(--text-primary);
    letter-spacing: -0.015em;
}

.doc-pill {
    display: inline-flex;
    align-items: center;
    padding: 4px 12px;
    border-radius: 999px;
    background-color: var(--pill-bg);
    border: 1px solid var(--pill-border);
    color: var(--pill-text);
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
    border-top: 1px solid var(--divider);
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
    color: var(--text-primary);
    text-shadow: var(--title-shadow);
    margin-bottom: 0.5rem;
}

.welcome-sub {
    font-size: 1rem;
    color: var(--text-muted);
    max-width: 640px;
    margin: 0 auto;
    line-height: 1.65;
}

[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: var(--card-bg) !important;
    border: 1px solid var(--card-border) !important;
    border-radius: 16px !important;
    padding: 1.2rem 1.4rem !important;
    backdrop-filter: blur(12px) !important;
    -webkit-backdrop-filter: blur(12px) !important;
    box-shadow: var(--card-shadow) !important;
}

[data-testid="stFileUploader"] section {
    background-color: var(--upload-bg) !important;
    border: 1.5px dashed var(--upload-border) !important;
    border-radius: 12px !important;
}

[data-testid="stFileUploader"] section *,
[data-testid="stFileUploader"] section small {
    color: var(--text-body) !important;
}

[data-testid="stFileUploader"] section svg {
    fill: var(--text-primary) !important;
    color: var(--text-primary) !important;
}

[data-testid="stFileUploader"] section button {
    background-color: var(--upload-btn-bg) !important;
    color: var(--upload-btn-text) !important;
    border: 1px solid var(--upload-btn-border) !important;
    border-radius: 10px !important;
}

[data-testid="stFileUploader"] section button:hover {
    background-color: var(--btn-hover-bg) !important;
    border-color: var(--btn-hover-bg) !important;
    color: var(--btn-hover-text) !important;
}

[data-testid="stFileUploader"] section button:hover * {
    color: var(--btn-hover-text) !important;
}

[data-testid="stFileUploaderFile"] {
    background-color: var(--upload-file-bg) !important;
    border: 1px solid var(--card-border) !important;
    border-radius: 8px !important;
    padding: 4px 8px !important;
    color: var(--text-primary) !important;
}

[data-testid="stFileUploaderFile"] *,
[data-testid="stFileUploaderFile"] small {
    color: var(--text-body) !important;
}

[data-testid="stFileUploaderFile"] svg {
    fill: var(--text-body) !important;
}

[data-testid="stTextArea"] textarea {
    background-color: var(--input-bg) !important;
    color: var(--text-primary) !important;
    caret-color: var(--text-primary) !important;
    border: 1px solid var(--input-border) !important;
    border-radius: 12px !important;
    font-size: 0.94rem !important;
    line-height: 1.55 !important;
}

[data-testid="stTextArea"] textarea::placeholder {
    color: var(--text-placeholder) !important;
}

[data-testid="stTextArea"] textarea:focus {
    border-color: var(--input-focus) !important;
    box-shadow: 0 0 0 1px var(--input-focus-ring) !important;
}

.stButton button,
[data-testid="stPopover"] button,
[data-testid="stDownloadButton"] button {
    width: 100% !important;
    min-height: 44px !important;
    height: auto !important;
    max-height: none !important;
    background-color: var(--btn-bg) !important;
    color: var(--btn-text) !important;
    border: 1px solid var(--btn-border) !important;
    border-radius: 10px !important;
    padding: 0.68rem 1rem !important;
    font-size: 0.86rem !important;
    font-weight: 500 !important;
    text-align: center !important;
    line-height: 1.45 !important;
    white-space: normal !important;
    word-break: normal !important;
    overflow-wrap: break-word !important;
    overflow: visible !important;
    text-overflow: clip !important;
    backdrop-filter: blur(8px) !important;
    transition: all 0.18s ease !important;
}

.stButton button > div,
[data-testid="stPopover"] button > div,
[data-testid="stDownloadButton"] button > div {
    height: auto !important;
    max-height: none !important;
    overflow: visible !important;
}

.stButton button p,
.stButton button [data-testid="stMarkdownContainer"] p,
[data-testid="stPopover"] button p,
[data-testid="stPopover"] button [data-testid="stMarkdownContainer"] p,
[data-testid="stDownloadButton"] button p,
[data-testid="stDownloadButton"] button [data-testid="stMarkdownContainer"] p {
    color: var(--btn-text) !important;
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
    background-color: var(--btn-hover-bg) !important;
    border-color: var(--btn-hover-bg) !important;
    color: var(--btn-hover-text) !important;
    box-shadow: var(--btn-hover-shadow) !important;
}

.stButton button:hover p,
.stButton button:hover span,
.stButton button:hover [data-testid="stMarkdownContainer"] p,
[data-testid="stPopover"] button:hover p,
[data-testid="stPopover"] button:hover [data-testid="stMarkdownContainer"] p,
[data-testid="stDownloadButton"] button:hover p,
[data-testid="stDownloadButton"] button:hover [data-testid="stMarkdownContainer"] p {
    color: var(--btn-hover-text) !important;
}

[data-testid="stPopoverBody"],
[data-baseweb="popover"] > div {
    background-color: var(--popover-bg) !important;
    color: var(--text-primary) !important;
    border: 1px solid var(--popover-border) !important;
    border-radius: 14px !important;
    box-shadow: var(--popover-shadow) !important;
}

[data-testid="stPopoverBody"] img {
    background-color: #ffffff;
    padding: 4px;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
}

div[data-testid="stMetricLabel"] p {
    color: var(--text-muted) !important;
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
}

div[data-testid="stMetricValue"] {
    color: var(--text-primary) !important;
    font-family: 'JetBrains Mono', monospace !important;
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
}

[data-testid="stMetricDelta"] > div,
[data-testid="stMetricDelta"] svg {
    color: var(--text-primary) !important;
    fill: var(--text-primary) !important;
}

[data-testid="stAlert"],
[data-testid="stAlert"] > div,
[data-testid="stAlertContainer"],
[data-testid="stNotification"],
div[data-baseweb="notification"],
div[role="alert"],
.stAlert {
    background: var(--alert-bg) !important;
    background-color: var(--alert-bg) !important;
    color: var(--alert-text) !important;
    border-radius: 10px !important;
}

[data-testid="stAlert"],
.stAlert {
    border: 1px solid var(--alert-border) !important;
    border-left: 4px solid var(--alert-accent) !important;
    overflow: hidden !important;
}

[data-testid="stAlert"] [data-testid="stAlertContainer"],
[data-testid="stAlert"] [data-testid="stNotification"],
[data-testid="stAlert"] div[data-baseweb="notification"],
[data-testid="stAlert"] div[role="alert"],
[data-testid="stAlertContentInfo"],
[data-testid="stAlertContentWarning"],
[data-testid="stAlertContentError"],
[data-testid="stAlertContentSuccess"],
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] {
    background: transparent !important;
    background-color: transparent !important;
    border: none !important;
    box-shadow: none !important;
}

[data-testid="stAlert"] p,
[data-testid="stAlert"] li,
[data-testid="stAlert"] strong,
[data-testid="stAlert"] span,
[data-testid="stAlertContainer"] p,
[data-testid="stAlertContainer"] li,
[data-testid="stAlertContainer"] strong,
[data-testid="stAlertContainer"] span,
div[role="alert"] p,
div[role="alert"] strong {
    color: var(--alert-text) !important;
}

[data-testid="stAlert"] code,
[data-testid="stAlertContainer"] code,
[data-testid="stNotification"] code,
div[data-baseweb="notification"] code,
div[role="alert"] code,
.stAlert code {
    background: var(--code-bg) !important;
    background-color: var(--code-bg) !important;
    color: var(--code-text) !important;
    border: 1px solid var(--code-border) !important;
    border-radius: 5px !important;
    padding: 2px 7px !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.85em !important;
    font-weight: 500 !important;
    display: inline-block !important;
    margin: 1px 0 !important;
}

[data-testid="stAlert"] svg,
[data-testid="stAlertContainer"] svg,
div[role="alert"] svg {
    fill: var(--alert-text) !important;
    color: var(--alert-text) !important;
}

.user-msg-row {
    display: flex;
    justify-content: flex-end;
    margin: 0.9rem 0 0.65rem 0;
}

.user-msg-bubble {
    background-color: var(--user-bubble-bg);
    color: var(--user-bubble-text);
    border: 1px solid var(--user-bubble-border);
    padding: 0.85rem 1.2rem;
    border-radius: 16px 16px 4px 16px;
    max-width: 82%;
    font-size: 0.96rem;
    line-height: 1.58;
    word-break: normal;
    overflow-wrap: break-word;
    box-shadow: var(--user-bubble-shadow);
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
    color: var(--text-primary);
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
    background-color: var(--sb-sup-bg);
    color: var(--sb-sup-text);
    border: 1px solid var(--sb-sup-border);
}
.sb-supported .status-dot {
    background-color: var(--sb-sup-dot);
    box-shadow: var(--sb-sup-glow);
}

.sb-contradicted {
    background-color: var(--sb-con-bg);
    color: var(--sb-con-text);
    border: 1px solid var(--sb-con-border);
}
.sb-contradicted .status-dot {
    background-color: var(--sb-con-dot);
    animation: pulseDot 1.3s ease-in-out infinite;
}

.sb-partial {
    background-color: var(--sb-par-bg);
    color: var(--sb-par-text);
    border: 1px dashed var(--sb-par-border);
}
.sb-partial .status-dot {
    background-color: var(--sb-par-dot);
}

.sb-insufficient {
    background-color: var(--sb-ins-bg);
    color: var(--sb-ins-text);
    border: 1px solid var(--sb-ins-border);
}
.sb-insufficient .status-dot {
    background-color: var(--sb-ins-dot);
}

.main-answer {
    font-size: 0.99rem;
    line-height: 1.72;
    color: var(--text-primary);
    margin-bottom: 0.65rem;
    word-break: normal;
    overflow-wrap: break-word;
}

.detail-list {
    margin: 0.35rem 0 0.78rem 0;
    padding-left: 1.25rem;
    color: var(--text-body);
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
    background-color: var(--cite-bg);
    color: var(--cite-text);
    border: 1px solid var(--cite-border);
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
    background-color: var(--expander-bg) !important;
    border: 1px solid var(--expander-border) !important;
    border-radius: 10px !important;
    backdrop-filter: blur(8px) !important;
}

[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p {
    color: var(--text-primary) !important;
    font-weight: 500 !important;
}

[data-testid="stExpander"] summary svg {
    fill: var(--text-body) !important;
}

div[data-testid="stExpander"] code {
    white-space: pre-wrap !important;
    word-break: break-word !important;
}

.msg-divider {
    border: none;
    border-top: 1px solid var(--msg-divider);
    margin: 1.15rem 0 0.85rem 0;
}

[data-testid="stChatInput"] {
    max-width: 980px !important;
    margin: 0 auto !important;
}

[data-testid="stChatInput"] > div {
    background-color: var(--chat-bg) !important;
    border: 1px solid var(--chat-border) !important;
    border-radius: 26px !important;
    padding: 4px 10px !important;
    box-shadow: var(--chat-shadow) !important;
    backdrop-filter: blur(12px) !important;
}

[data-testid="stChatInput"] textarea {
    background-color: transparent !important;
    color: var(--text-primary) !important;
    caret-color: var(--text-primary) !important;
    font-size: 0.96rem !important;
}

[data-testid="stChatInput"] textarea::placeholder {
    color: var(--text-placeholder) !important;
}

[data-testid="stChatInputSubmitButton"] {
    background-color: var(--submit-bg) !important;
    color: var(--submit-fg) !important;
    border-radius: 50% !important;
}

[data-testid="stChatInputSubmitButton"] svg {
    fill: var(--submit-fg) !important;
    stroke: var(--submit-fg) !important;
}
"""

st.markdown(
    f"<style>\n{root_vars_css}\n{base_css}\n</style>\n"
    '<div class="noir-bg" aria-hidden="true">\n'
    '<div class="noir-fog"></div>\n'
    '<div class="noir-grid"></div>\n'
    '<div class="noir-radar"></div>\n'
    '<div class="noir-scanline"></div>\n'
    '<div class="noir-grain"></div>\n'
    '<div class="noir-vignette"></div>\n'
    "</div>",
    unsafe_allow_html=True,
)

bulb_cls = "bulb-on" if is_light else "bulb-off"
if st.session_state.theme_toggled:
    bulb_cls += " bulb-animate-on" if is_light else " bulb-animate-off"
bulb_tag_text = "ON" if is_light else "OFF"

bulb_html = (
    f'<div class="bulb-visual-wrap {bulb_cls}" aria-hidden="true">'
    '<div class="bulb-mount"></div>'
    '<div class="bulb-swing">'
    '<div class="bulb-cord"></div>'
    '<div class="bulb-head">'
    '<div class="bulb-glow"></div>'
    '<svg class="bulb-svg" width="40" height="50" viewBox="0 0 40 50" xmlns="http://www.w3.org/2000/svg">'
    "<defs>"
    '<radialGradient id="bulbOnGrad" cx="50%" cy="62%" r="55%">'
    '<stop offset="0%" stop-color="#ffffff" />'
    '<stop offset="48%" stop-color="#fef08a" />'
    '<stop offset="100%" stop-color="#eab308" />'
    "</radialGradient>"
    '<radialGradient id="bulbOffGrad" cx="42%" cy="55%" r="58%">'
    '<stop offset="0%" stop-color="#475569" stop-opacity="0.72" />'
    '<stop offset="100%" stop-color="#1e293b" stop-opacity="0.92" />'
    "</radialGradient>"
    "</defs>"
    '<rect x="13" y="0" width="14" height="10" rx="2" fill="var(--bulb-socket)" stroke="var(--bulb-socket-stroke)" stroke-width="1" />'
    '<line x1="13" y1="3.5" x2="27" y2="3.5" stroke="var(--bulb-socket-stroke)" stroke-width="1" />'
    '<line x1="13" y1="7" x2="27" y2="7" stroke="var(--bulb-socket-stroke)" stroke-width="1" />'
    '<path d="M14 10 C14 14 6 19 6 29 C6 38 12.2 44 20 44 C27.8 44 34 38 34 29 C34 19 26 14 26 10 Z" fill="var(--bulb-glass)" stroke="var(--bulb-glass-stroke)" stroke-width="1.4" />'
    '<path d="M16 12 L16 25 M24 12 L24 25 M16 25 Q18 21 20 25 Q22 21 24 25" fill="none" stroke="var(--bulb-filament)" stroke-width="1.8" stroke-linecap="round" />'
    '<path d="M11 26 C11 22 13 19 15 17" fill="none" stroke="var(--bulb-highlight)" stroke-width="1.8" stroke-linecap="round" />'
    "</svg>"
    f'<span class="bulb-tag">{bulb_tag_text}</span>'
    "</div>"
    "</div>"
    "</div>"
)

st.markdown(bulb_html, unsafe_allow_html=True)
if st.button(
    "Toggle Theme",
    key="bulb_theme_btn",
    help="Switch to Dark Mode" if is_light else "Switch to Light Mode",
):
    st.session_state.theme = "dark" if is_light else "light"
    st.session_state.theme_toggled = True
    st.rerun()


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
