"""
ui_components.py
Clean, broadcast-grade Rajasthan Royals-inspired Design System,
cached data pipeline, global sidebar filters, verified player portraits,
reusable Strong/Weak points panels, and Plotly dark-royal theme helpers.
(Independent competition analytics platform — not an official franchise product.)
"""
import base64
import json
import os
import sys
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from analysis.constants import (
    DEFAULT_BATTER_WEIGHTS,
    DEFAULT_BOWLER_WEIGHTS,
)
from analysis.pipeline import build_base_dataset, filter_deliveries, run_full_analysis
from assets.logo import render_logo_html

IMAGE_SOURCES_PATH = os.path.join(ROOT, "assets", "image_sources.json")
PDF_REPORT_PATH = os.path.join(ROOT, "reports", "generated_reports", "royal_scout_report.pdf")

RR_COLORS = {
    "pink": "#EA1A85",
    "pink_bright": "#FF2E93",
    "pink_soft": "#F472B6",
    "royal_blue": "#254AA5",
    "blue_bright": "#3B82F6",
    "navy_deep": "#0B1021",
    "navy_card": "#131B35",
    "gold": "#F5C542",
    "gold_soft": "#FCD34D",
    "white": "#F8FAFC",
    "muted": "#94A3B8",
    "border": "#243056",
    "success": "#10B981",
    "warning": "#F59E0B",
    "danger": "#F43F5E",
}

GLOBAL_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Montserrat:wght@700;800;900&family=Rajdhani:wght@600;700&display=swap');

/* ── Clean Deep Royal Midnight Canvas (No Noise / No Stripes) ── */
.stApp {
    background-color: #0B1021 !important;
    background-image:
        radial-gradient(ellipse 55% 38% at 95% 0%, rgba(234, 26, 133, 0.14) 0%, transparent 70%),
        radial-gradient(ellipse 45% 38% at 0% 100%, rgba(37, 74, 165, 0.16) 0%, transparent 70%) !important;
    color: #F8FAFC;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

.block-container {
    padding-top: 1.5rem !important;
    padding-bottom: 2.5rem !important;
    max-width: 1420px;
}

/* ── Sidebar: Sleek Rajasthan Royals War-Room Navigation Rail ── */
[data-testid="stSidebarNav"] {
    display: none !important;
}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #090F22 0%, #0E1630 55%, #12122B 100%) !important;
    border-right: 1px solid rgba(234, 26, 133, 0.24) !important;
    box-shadow: 4px 0 24px rgba(0, 0, 0, 0.38) !important;
}
[data-testid="stSidebar"] > div:first-child {
    padding-top: 0 !important;
}
[data-testid="stSidebarHeader"] {
    height: 1.5rem !important;
    min-height: 0 !important;
    padding: 0.35rem 0.75rem 0 0.75rem !important;
    margin-bottom: 0 !important;
}
[data-testid="stSidebarContent"] {
    padding-top: 0 !important;
}
[data-testid="stSidebarUserContent"] {
    padding-top: 0.25rem !important;
    padding-bottom: 0.75rem !important;
}
.rr-sidebar-brand {
    background: linear-gradient(135deg, rgba(234, 26, 133, 0.14) 0%, rgba(19, 27, 53, 0.96) 55%, rgba(37, 74, 165, 0.22) 100%);
    border: 1px solid rgba(234, 26, 133, 0.36);
    border-top: 3px solid #EA1A85;
    border-radius: 13px;
    padding: 9px 11px 8px 11px;
    margin-bottom: 6px;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.32);
}
.rr-nav-section-lbl {
    font-family: 'Montserrat', sans-serif;
    font-size: 0.64rem;
    font-weight: 800;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    color: #64748B;
    margin: 6px 4px 4px 4px;
}
[data-testid="stSidebar"] [data-testid="stPageLink"] {
    margin-bottom: 2px !important;
}
[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"] {
    display: flex !important;
    align-items: center !important;
    gap: 8px !important;
    padding: 6px 11px !important;
    border-radius: 9px !important;
    background: rgba(255, 255, 255, 0.025) !important;
    border: 1px solid rgba(255, 255, 255, 0.05) !important;
    color: #CBD5E1 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 0.83rem !important;
    font-weight: 600 !important;
    transition: all 0.16s ease !important;
}
[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"]:hover {
    background: rgba(234, 26, 133, 0.14) !important;
    border-color: rgba(234, 26, 133, 0.45) !important;
    color: #FFFFFF !important;
    transform: translateX(3px);
}
[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][aria-current="page"] {
    background: linear-gradient(90deg, rgba(234, 26, 133, 0.28) 0%, rgba(37, 74, 165, 0.24) 100%) !important;
    border: 1px solid rgba(234, 26, 133, 0.65) !important;
    border-left: 3.5px solid #EA1A85 !important;
    color: #FFFFFF !important;
    box-shadow: 0 4px 14px rgba(234, 26, 133, 0.20) !important;
}
[data-testid="stSidebar"] [data-testid="stExpander"] {
    background: rgba(19, 27, 53, 0.72) !important;
    border: 1px solid rgba(255, 255, 255, 0.09) !important;
    border-radius: 11px !important;
    margin-top: 8px !important;
}
.rr-sidebar-footer {
    background: rgba(19, 27, 53, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.07);
    border-radius: 10px;
    padding: 9px 11px;
    font-size: 0.71rem;
    color: #94A3B8;
    line-height: 1.5;
    margin-top: 8px;
}

/* ── Responsive Multi-Player Comparison Card Grid ────────────── */
.compare-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(195px, 1fr));
    gap: 12px;
    margin: 10px 0 18px 0;
}
.compare-mini-card {
    background: #131B35;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 13px;
    padding: 13px 12px;
    text-align: center;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.20);
    transition: transform 0.16s ease, border-color 0.16s ease;
}
.compare-mini-card:hover {
    transform: translateY(-2px);
    border-color: rgba(234, 26, 133, 0.50);
}

[data-testid="stHeader"] {
    background: rgba(11, 16, 33, 0.82) !important;
    backdrop-filter: blur(12px);
    border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}

/* ── Typography (Scoped safely — never breaks Streamlit widgets) */
h1, h2, h3, h4, h5 {
    color: #F8FAFC !important;
    font-family: 'Montserrat', sans-serif !important;
    letter-spacing: -0.01em;
}
.stMarkdown a { color: #F472B6 !important; text-decoration: none; }
.stMarkdown a:hover { color: #FCD34D !important; }

/* ── Slim Royal Broadcast Top Bar ────────────────────────────── */
.top-nav-banner {
    position: relative;
    background: linear-gradient(120deg, #131B35 0%, #162040 65%, #26163A 100%);
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 14px;
    padding: 16px 22px;
    margin-bottom: 18px;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25);
    overflow: hidden;
}
.top-nav-banner::before {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: linear-gradient(90deg, #EA1A85 0%, #EA1A85 45%, #254AA5 100%);
}
.top-nav-row {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
}
.brand-title {
    font-family: 'Montserrat', sans-serif !important;
    font-size: 1.38rem;
    font-weight: 800;
    color: #F8FAFC !important;
    letter-spacing: 0.6px;
    text-transform: uppercase;
}
.brand-title span.pink { color: #EA1A85 !important; }
.brand-title span.gold { color: #64748B !important; font-weight: 500; margin: 0 4px; }
.brand-sub {
    font-family: 'Inter', sans-serif !important;
    font-size: 0.78rem;
    font-weight: 500;
    color: #94A3B8 !important;
    letter-spacing: 0.8px;
    text-transform: uppercase;
    margin-top: 3px;
}
.status-pill {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 999px;
    font-family: 'Inter', sans-serif !important;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.3px;
    margin-left: 6px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    background: rgba(255, 255, 255, 0.05);
    color: #E2E8F0 !important;
}
.status-pill-pink {
    background: rgba(234, 26, 133, 0.16);
    border-color: rgba(234, 26, 133, 0.45);
    color: #F9A8D4 !important;
}
.status-pill-gold {
    background: rgba(37, 74, 165, 0.24);
    border-color: rgba(59, 130, 246, 0.40);
    color: #BFDBFE !important;
}
.status-pill-ok {
    background: rgba(16, 185, 129, 0.15);
    border-color: rgba(16, 185, 129, 0.40);
    color: #6EE7B7 !important;
}

/* ── Clean Telemetry KPI Cards ───────────────────────────────── */
.metric-card {
    position: relative;
    background: #131B35;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 12px;
    padding: 15px 14px 13px 14px;
    text-align: left;
    margin: 4px 0 12px 0;
    box-shadow: 0 2px 12px rgba(0, 0, 0, 0.18);
    transition: border-color 0.18s ease, transform 0.18s ease;
    overflow: hidden;
}
.metric-card::before {
    content: "";
    position: absolute;
    top: 0; left: 0; bottom: 0;
    width: 3.5px;
    background: #EA1A85;
}
.metric-card-blue::before { background: #3B82F6; }
.metric-card-gold::before { background: #F5C542; }
.metric-card:hover {
    transform: translateY(-2px);
    border-color: rgba(234, 26, 133, 0.45);
}
.metric-value {
    font-family: 'Rajdhani', sans-serif !important;
    font-size: 1.95rem;
    font-weight: 700;
    color: #F8FAFC !important;
    line-height: 1.08;
    font-variant-numeric: tabular-nums;
}
.metric-value-pink { color: #F8FAFC !important; }
.metric-value-gold { color: #FCD34D !important; }
.metric-label {
    font-family: 'Inter', sans-serif !important;
    font-size: 0.70rem;
    color: #94A3B8 !important;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    margin-top: 4px;
    font-weight: 600;
}
.metric-delta {
    font-size: 0.76rem;
    color: #CBD5E1 !important;
    margin-top: 4px;
    font-weight: 500;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

/* ── Section Headers ─────────────────────────────────────────── */
.section-header {
    font-family: 'Montserrat', sans-serif !important;
    color: #F8FAFC !important;
    font-size: 1.08rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.7px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.10);
    padding-bottom: 8px;
    margin: 24px 0 14px 0;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
}
.section-header span.accent { color: #EA1A85 !important; }

/* ── Sleek Player Cards & Podiums ────────────────────────────── */
.player-card {
    position: relative;
    background: #131B35;
    border-radius: 14px;
    border: 1px solid rgba(255, 255, 255, 0.08);
    padding: 18px 20px;
    margin: 8px 0 14px 0;
    box-shadow: 0 4px 18px rgba(0, 0, 0, 0.22);
    transition: border-color 0.18s ease;
}
.player-card:hover {
    border-color: rgba(234, 26, 133, 0.45);
}
.podium-card-gold {
    border: 1px solid rgba(245, 197, 66, 0.45) !important;
    background: linear-gradient(135deg, rgba(245, 197, 66, 0.07) 0%, #131B35 42%) !important;
}
.podium-card-pink {
    border: 1px solid rgba(234, 26, 133, 0.42) !important;
    background: linear-gradient(135deg, rgba(234, 26, 133, 0.08) 0%, #131B35 45%) !important;
}
.podium-card-blue {
    border: 1px solid rgba(59, 130, 246, 0.38) !important;
}
.data-unavailable {
    border: 1px dashed rgba(245, 158, 11, 0.42) !important;
    background: rgba(19, 27, 53, 0.78) !important;
}

/* ── Rank Badges ─────────────────────────────────────────────── */
.rank-badge {
    background: #1E294B;
    border: 1.5px solid rgba(255, 255, 255, 0.18);
    border-radius: 10px;
    width: 42px;
    height: 42px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    color: #F8FAFC !important;
    font-family: 'Rajdhani', sans-serif !important;
    font-weight: 700;
    font-size: 1.15rem;
    flex-shrink: 0;
}
.rank-badge-gold {
    background: linear-gradient(135deg, #FCD34D, #D97706) !important;
    color: #0B1021 !important;
    border-color: #FEF08A !important;
}
.rank-badge-pink {
    background: linear-gradient(135deg, #EA1A85, #BE185D) !important;
    color: #FFFFFF !important;
    border-color: rgba(244, 114, 182, 0.65) !important;
}
.rank-badge-na {
    background: #1A2444 !important;
    color: #94A3B8 !important;
    border-color: rgba(148, 163, 184, 0.25) !important;
}

/* ── Inline Stat Strip Inside Cards ──────────────────────────── */
.stat-strip {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(115px, 1fr));
    gap: 8px;
    margin: 12px 0;
}
.stat-pill-box {
    background: rgba(11, 16, 33, 0.58);
    border: 1px solid rgba(255, 255, 255, 0.07);
    border-radius: 9px;
    padding: 8px 10px;
}
.stat-pill-val {
    font-family: 'Rajdhani', sans-serif;
    font-size: 1.18rem;
    font-weight: 700;
    color: #F8FAFC;
    line-height: 1.1;
}
.stat-pill-lbl {
    font-size: 0.66rem;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    color: #94A3B8;
    margin-top: 2px;
    font-weight: 600;
}

/* ── Badges ──────────────────────────────────────────────────── */
.provisional-badge {
    display: inline-block;
    background: rgba(245, 158, 11, 0.14);
    border: 1px solid rgba(245, 158, 11, 0.45);
    color: #FCD34D !important;
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 0.70rem;
    font-weight: 700;
    letter-spacing: 0.4px;
}
.reliable-badge {
    display: inline-block;
    background: rgba(16, 185, 129, 0.14);
    border: 1px solid rgba(16, 185, 129, 0.45);
    color: #6EE7B7 !important;
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 0.70rem;
    font-weight: 700;
    letter-spacing: 0.4px;
}
.unavail-badge {
    display: inline-block;
    background: rgba(244, 63, 94, 0.14);
    border: 1px solid rgba(244, 63, 94, 0.45);
    color: #FDA4AF !important;
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 0.70rem;
    font-weight: 700;
    letter-spacing: 0.4px;
}
.role-chip {
    display: inline-block;
    background: rgba(37, 74, 165, 0.24);
    border: 1px solid rgba(59, 130, 246, 0.42);
    color: #DBEAFE !important;
    border-radius: 999px;
    padding: 2px 10px;
    font-size: 0.73rem;
    font-weight: 600;
}
.tag-strength {
    display: inline-block;
    background: rgba(16, 185, 129, 0.12);
    border: 1px solid rgba(16, 185, 129, 0.35);
    color: #A7F3D0 !important;
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 0.78rem;
    margin: 3px 4px 3px 0;
}
.tag-risk {
    display: inline-block;
    background: rgba(244, 63, 94, 0.12);
    border: 1px solid rgba(244, 63, 94, 0.35);
    color: #FECDD3 !important;
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 0.78rem;
    margin: 3px 0;
}

/* ── Strong Points vs Weak Points to Work On Panels ──────────── */
.sw-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
    gap: 12px;
    margin: 10px 0 8px 0;
}
.sw-strong-box {
    background: rgba(16, 185, 129, 0.07);
    border: 1px solid rgba(16, 185, 129, 0.25);
    border-left: 3.5px solid #10B981;
    border-radius: 10px;
    padding: 12px 14px;
}
.sw-weak-box {
    background: rgba(244, 63, 94, 0.07);
    border: 1px solid rgba(244, 63, 94, 0.25);
    border-left: 3.5px solid #F43F5E;
    border-radius: 10px;
    padding: 12px 14px;
}
.sw-title-strong {
    font-family: 'Montserrat', sans-serif;
    font-size: 0.72rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    color: #6EE7B7;
    margin-bottom: 6px;
}
.sw-title-weak {
    font-family: 'Montserrat', sans-serif;
    font-size: 0.72rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    color: #FDA4AF;
    margin-bottom: 6px;
}
.sw-list {
    margin: 0;
    padding-left: 16px;
    font-size: 0.82rem;
    color: #E2E8F0;
    line-height: 1.5;
}
.sw-list li {
    margin-bottom: 4px;
    color: #E2E8F0;
}

/* ── Tactical Callout Boxes ──────────────────────────────────── */
.why-pick-box {
    background: rgba(234, 26, 133, 0.07);
    border: 1px solid rgba(234, 26, 133, 0.28);
    border-left: 3.5px solid #EA1A85;
    border-radius: 10px;
    padding: 11px 15px;
    margin-top: 8px;
    font-size: 0.84rem;
    color: #E2E8F0 !important;
    line-height: 1.52;
}
.why-pick-title {
    font-family: 'Montserrat', sans-serif !important;
    font-size: 0.71rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.9px;
    color: #F9A8D4 !important;
    margin-bottom: 4px;
}
.fc-pedigree-box {
    background: rgba(37, 74, 165, 0.14);
    border: 1px solid rgba(59, 130, 246, 0.30);
    border-left: 3.5px solid #F5C542;
    border-radius: 10px;
    padding: 10px 14px;
    margin-top: 8px;
    font-size: 0.82rem;
    color: #CBD5E1 !important;
    line-height: 1.48;
}
.insight-box {
    background: #131B35;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-left: 3.5px solid #EA1A85;
    border-radius: 11px;
    padding: 14px 16px;
    margin: 8px 0;
}
.formula-box {
    background: #0F172E;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-left: 3.5px solid #F5C542;
    border-radius: 11px;
    padding: 14px 16px;
    margin: 10px 0;
}

/* ── Clean Tabs, Buttons & DataFrames ────────────────────────── */
.stTabs [data-baseweb="tab-list"] {
    gap: 6px;
    background: #111830;
    padding: 5px;
    border-radius: 10px;
    border: 1px solid rgba(255, 255, 255, 0.08);
}
.stTabs [data-baseweb="tab"] {
    border-radius: 7px !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.84rem !important;
    color: #94A3B8 !important;
    padding: 8px 16px !important;
}
.stTabs [aria-selected="true"] {
    background: #EA1A85 !important;
    color: #FFFFFF !important;
}
.stButton > button, .stDownloadButton > button {
    background: #EA1A85 !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 9px !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    transition: background 0.16s ease, transform 0.16s ease !important;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    background: #D11474 !important;
    transform: translateY(-1px);
}
[data-testid="stDataFrame"] {
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    overflow: hidden;
}
</style>
"""


def inject_css() -> None:
    st.markdown(GLOBAL_CSS, unsafe_allow_html=True)


@st.cache_resource(show_spinner="Loading ROYAL SCOUT War-Room dataset...")
def get_base_data() -> Tuple[Dict[str, Any], str]:
    base = build_base_dataset()
    refreshed_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    return base, refreshed_at


@st.cache_resource(show_spinner=False)
def _get_cached_analysis(
    formats_key: Tuple[str, ...],
    seasons_key: Tuple[str, ...],
    stages_key: Tuple[str, ...],
    teams_key: Tuple[str, ...],
    bat_w_key: Tuple[Tuple[str, float], ...],
    bowl_w_key: Tuple[Tuple[str, float], ...],
) -> Dict[str, Any]:
    """Zero-copy cached analysis lookup: instant (<1ms) for default & repeated filter views."""
    base, _ = get_base_data()
    is_default_filters = not (formats_key or seasons_key or stages_key or teams_key)
    bat_w = dict(bat_w_key)
    bowl_w = dict(bowl_w_key)
    is_default_weights = (bat_w == DEFAULT_BATTER_WEIGHTS) and (bowl_w == DEFAULT_BOWLER_WEIGHTS)

    if is_default_filters and is_default_weights and "default_results" in base:
        return base["default_results"]

    bbb_filtered = filter_deliveries(
        base["bbb_ctx"],
        seasons=list(seasons_key) or None,
        comp_categories=list(formats_key) or None,
        over_stages=list(stages_key) or None,
        teams=list(teams_key) or None,
    )
    results = run_full_analysis(
        base,
        bbb_filtered=bbb_filtered,
        batter_weights=bat_w,
        bowler_weights=bowl_w,
    )
    results["bbb_filtered"] = bbb_filtered
    return results


@st.cache_resource(show_spinner=False)
def get_image_sources() -> Dict[str, Any]:
    if os.path.exists(IMAGE_SOURCES_PATH):
        with open(IMAGE_SOURCES_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"players": {}}


@st.cache_resource(show_spinner=False)
def _img_to_base64(rel_path: str) -> Optional[str]:
    full = os.path.join(ROOT, rel_path)
    if not os.path.exists(full):
        return None
    with open(full, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def player_avatar_html(player_name: str, size: int = 84, ring_color: str = "#EA1A85") -> str:
    """
    Render verified player photograph if locally cached & verified in image_sources.json;
    otherwise render a sleek Rajasthan Royals crest initials emblem.
    """
    sources = get_image_sources()
    meta = sources.get("players", {}).get(player_name, {})
    photo_rel = meta.get("photo")
    verified = bool(meta.get("verified", False))

    if verified and photo_rel:
        b64 = _img_to_base64(photo_rel)
        if b64:
            credit = meta.get("credit") or "Wikimedia Commons"
            lic = meta.get("license") or ""
            tip = f"{player_name} — Verified portrait ({credit} {lic})".replace('"', "'")
            return (
                f'<img src="data:image/jpeg;base64,{b64}" title="{tip}" '
                f'style="width:{size}px;height:{size}px;border-radius:50%;object-fit:cover;'
                f'border:2.5px solid {ring_color};flex-shrink:0;" />'
            )

    parts = [p.strip(".") for p in player_name.split() if p.strip(".")]
    inits = (parts[0][0] + parts[-1][0]).upper() if len(parts) >= 2 else player_name[:2].upper()
    font_px = max(14, int(size * 0.35))
    return (
        f'<div title="Verified Wikimedia photo unavailable — showing Royals initials emblem" '
        f'style="width:{size}px;height:{size}px;border-radius:50%;'
        f'background:linear-gradient(135deg, #EA1A85 0%, #254AA5 100%);'
        f'border:2px solid rgba(255,255,255,0.22);display:inline-flex;align-items:center;justify-content:center;'
        f'color:#FFFFFF;font-family:Montserrat,sans-serif;font-weight:800;font-size:{font_px}px;'
        f'letter-spacing:0.5px;flex-shrink:0;">{inits}</div>'
    )


def render_strengths_weaknesses_html(
    strong_points: List[str],
    weak_points: List[str],
    title_strong: str = "Strong Points (Verified Real Data)",
    title_weak: str = "Weak Points to Work On (Coaching Focus)",
) -> str:
    """Render clean 2-column Strong Points vs Weak Points to Work On HTML panel (single-line safe for CommonMark)."""
    s_items = "".join(f"<li>{pt}</li>" for pt in (strong_points or ["Empirical profile available in data tables."]))
    w_items = "".join(f"<li>{pt}</li>" for pt in (weak_points or ["Continue tracking against IPL-level opposition."]))
    return (
        f'<div class="sw-grid">'
        f'<div class="sw-strong-box">'
        f'<div class="sw-title-strong">✓ {title_strong}</div>'
        f'<ul class="sw-list">{s_items}</ul>'
        f'</div>'
        f'<div class="sw-weak-box">'
        f'<div class="sw-title-weak">▲ {title_weak}</div>'
        f'<ul class="sw-list">{w_items}</ul>'
        f'</div>'
        f'</div>'
    )


def render_sidebar_and_filters(
    show_weight_controls: bool = False,
) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]:
    """Render Rajasthan Royals War-Room sidebar, filters, weight sliders & exports."""
    inject_css()
    base, refreshed_at = get_base_data()
    bbb_ctx = base["bbb_ctx"]
    audit = base["audit"]

    with st.sidebar:
        st.markdown(render_logo_html(width=252, height=69), unsafe_allow_html=True)

        # Custom Rajasthan Royals War-Room Navigation Rail (replaces ugly default 'app' nav)
        st.markdown('<div class="rr-nav-section-lbl">War-Room Navigation</div>', unsafe_allow_html=True)
        nav_items = [
            ("app.py", "War Room Home", "👑"),
            ("pages/1_Command_Centre.py", "Command Centre", "📊"),
            ("pages/2_Batter_Intelligence.py", "Batter Intelligence", "🏏"),
            ("pages/3_Bowler_Intelligence.py", "Bowler Intelligence", "🎯"),
            ("pages/4_Pressure_Lab.py", "Pressure Lab", "🔥"),
            ("pages/5_Player_Comparison.py", "Player Comparison", "⚖️"),
            ("pages/6_Scouting_Board.py", "Final Scouting Board", "🏆"),
            ("pages/7_Methodology.py", "Methodology & Audit", "📐"),
        ]
        for page_path, label, icon in nav_items:
            try:
                st.page_link(page_path, label=label, icon=icon, width="stretch")
            except Exception:
                pass

        flt_opts = base.get("filter_options") or {}
        all_formats = flt_opts.get("formats") or (
            sorted(bbb_ctx["comp_category"].dropna().unique().tolist()) if "comp_category" in bbb_ctx.columns else []
        )
        all_seasons = flt_opts.get("seasons") or (
            sorted(bbb_ctx["season"].dropna().astype(str).unique().tolist()) if "season" in bbb_ctx.columns else []
        )
        all_teams = flt_opts.get("teams") or (
            sorted(set(bbb_ctx["home_team"].dropna().unique()) | set(bbb_ctx["away_team"].dropna().unique()))
            if {"home_team", "away_team"}.issubset(bbb_ctx.columns)
            else []
        )
        all_stages = ["Powerplay", "Middle", "Death"]

        active_cnt = sum(
            len(st.session_state.get(k, []))
            for k in ["flt_formats", "flt_seasons", "flt_stages", "flt_teams"]
        )
        flt_title = f"🎛️ Dataset Filters ({active_cnt} active)" if active_cnt else "🎛️ Dataset Filters"

        st.markdown('<div class="rr-nav-section-lbl">Controls &amp; Exports</div>', unsafe_allow_html=True)
        with st.expander(flt_title, expanded=bool(active_cnt)):
            if st.button("Reset Filters", width="stretch"):
                for k in ["flt_formats", "flt_seasons", "flt_teams", "flt_stages"]:
                    if k in st.session_state:
                        st.session_state[k] = []
                st.rerun()

            sel_formats = st.multiselect(
                "Competition Format",
                options=all_formats,
                default=st.session_state.get("flt_formats", []),
                key="flt_formats",
                placeholder="All formats (IPL & T20I)",
            )
            sel_seasons = st.multiselect(
                "Season",
                options=all_seasons,
                default=st.session_state.get("flt_seasons", []),
                key="flt_seasons",
                placeholder="All seasons (2022–2026)",
            )
            sel_stages = st.multiselect(
                "Innings Stage",
                options=all_stages,
                default=st.session_state.get("flt_stages", []),
                key="flt_stages",
                placeholder="All stages (PP / Mid / Death)",
            )
            sel_teams = st.multiselect(
                "Team Filter",
                options=all_teams,
                default=st.session_state.get("flt_teams", []),
                key="flt_teams",
                placeholder="All teams",
            )

        bat_w = dict(DEFAULT_BATTER_WEIGHTS)
        bowl_w = dict(DEFAULT_BOWLER_WEIGHTS)
        if show_weight_controls:
            with st.expander("⚙️ Reliability Weights", expanded=False):
                st.caption("Weights auto-normalize to 100%.")
                st.markdown("**Batter Weights**")
                bat_w["pressure_sr"] = st.slider("Pressure SR (%)", 0, 50, 25, key="bw_sr") / 100.0
                bat_w["pressure_avg"] = st.slider("Pressure Avg (%)", 0, 50, 20, key="bw_avg") / 100.0
                bat_w["pressure_dot_control"] = st.slider("Dot-Ball Control (%)", 0, 40, 15, key="bw_dot") / 100.0
                bat_w["pressure_boundary"] = st.slider("Boundary Prod (%)", 0, 40, 15, key="bw_bnd") / 100.0
                bat_w["consistency"] = st.slider("Consistency (%)", 0, 40, 15, key="bw_con") / 100.0
                bat_w["sample_size"] = st.slider("Sample Reliability (%)", 0, 30, 10, key="bw_sam") / 100.0

                st.markdown("**Bowler Weights**")
                bowl_w["pressure_economy"] = st.slider("Pressure Econ (%)", 0, 50, 25, key="ww_econ") / 100.0
                bowl_w["pressure_wickets"] = st.slider("Pressure Wickets (%)", 0, 50, 20, key="ww_wkt") / 100.0
                bowl_w["pressure_dot_pct"] = st.slider("Pressure Dot% (%)", 0, 40, 15, key="ww_dot") / 100.0
                bowl_w["boundary_prevention"] = st.slider("Boundary Prev (%)", 0, 40, 15, key="ww_bpr") / 100.0
                bowl_w["consistency"] = st.slider("Consistency (%)", 0, 40, 15, key="ww_con") / 100.0
                bowl_w["sample_size"] = st.slider("Sample Reliability (%)", 0, 30, 10, key="ww_sam") / 100.0

        if os.path.exists(PDF_REPORT_PATH):
            st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
            with open(PDF_REPORT_PATH, "rb") as pf:
                st.download_button(
                    "📄 Download Scouting PDF",
                    data=pf.read(),
                    file_name="ROYAL_SCOUT_IPL2027_Report.pdf",
                    mime="application/pdf",
                    width="stretch",
                )

        if st.button("↻ Refresh Data Cache", width="stretch"):
            st.cache_resource.clear()
            st.cache_data.clear()
            st.rerun()

        st.markdown(
            f"""
            <div class="rr-sidebar-footer">
              <div style="color:#6EE7B7;font-weight:700;margin-bottom:2px;">● LIVE VERIFIED DATASET</div>
              <div>{audit['earliest_date']} → {audit['latest_date']}</div>
              <div><b>{audit['total_matches_with_bbb']:,}</b> matches · <b>{audit['total_deliveries']:,}</b> balls</div>
              <div style="color:#64748B;margin-top:4px;font-size:0.66rem;">Independent RR-inspired scouting suite. Not an official franchise product.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    results = _get_cached_analysis(
        tuple(sorted(sel_formats)),
        tuple(sorted(sel_seasons)),
        tuple(sorted(sel_stages)),
        tuple(sorted(sel_teams)),
        tuple(sorted(bat_w.items())),
        tuple(sorted(bowl_w.items())),
    )

    active_filters = {
        "formats": sel_formats,
        "seasons": sel_seasons,
        "stages": sel_stages,
        "teams": sel_teams,
        "refreshed_at": refreshed_at,
        "batter_weights": bat_w,
        "bowler_weights": bowl_w,
    }
    return base, results, active_filters


def render_top_bar(page_title: str, audit: Dict[str, Any], active_filters: Dict[str, Any]) -> None:
    """Render clean, slim Rajasthan Royals Broadcast Top Bar."""
    flt_parts = []
    if active_filters.get("formats"):
        flt_parts.append("Format: " + ", ".join(active_filters["formats"]))
    if active_filters.get("seasons"):
        flt_parts.append("Season: " + ", ".join(active_filters["seasons"]))
    if active_filters.get("stages"):
        flt_parts.append("Stage: " + ", ".join(active_filters["stages"]))
    if active_filters.get("teams"):
        flt_parts.append(f"Teams: {len(active_filters['teams'])}")
    flt_label = " · ".join(flt_parts) if flt_parts else "ALL SEASONS (2022–2026)"

    st.markdown(
        f"""
        <div class="top-nav-banner">
          <div class="top-nav-row">
            <div>
              <div class="brand-title">ROYAL <span class="pink">SCOUT</span> <span class="gold">/</span> {page_title}</div>
              <div class="brand-sub">IPL 2027 PRESSURE PERFORMANCE &amp; ALL-FORMAT SCOUTING PLATFORM</div>
            </div>
            <div style="text-align:right;">
              <span class="status-pill status-pill-ok">● VERIFIED DATA</span>
              <span class="status-pill status-pill-gold">{audit['total_matches_with_bbb']:,} Matches · {audit['total_deliveries']:,} Balls</span>
              <span class="status-pill status-pill-pink">{flt_label}</span>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def metric_card(label: str, value: str, delta: str = "", accent: str = "pink") -> None:
    if accent == "gold":
        cls, val_cls = "metric-card metric-card-gold", "metric-value metric-value-gold"
    elif accent == "blue":
        cls, val_cls = "metric-card metric-card-blue", "metric-value"
    else:
        cls, val_cls = "metric-card", "metric-value metric-value-pink"
    delta_html = f'<div class="metric-delta">{delta}</div>' if delta else ""
    st.markdown(
        f"""
        <div class="{cls}">
          <div class="metric-label">{label}</div>
          <div class="{val_cls}">{value}</div>
          {delta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def section_header(title: str, subtitle: str = "") -> None:
    sub_html = (
        f'<span style="font-size:0.78rem;font-weight:500;text-transform:none;letter-spacing:0.1px;color:#94A3B8;margin-left:auto;">{subtitle}</span>'
        if subtitle
        else ""
    )
    st.markdown(
        f'<div class="section-header"><span class="accent">▍</span> {title} {sub_html}</div>',
        unsafe_allow_html=True,
    )


def status_badge_html(status: str) -> str:
    if not status or "Insufficient" in status:
        return '<span class="unavail-badge">0 BBB DELIVERIES</span>'
    if "Provisional" in status:
        return f'<span class="provisional-badge">{status.upper()}</span>'
    return '<span class="reliable-badge">RELIABLE SAMPLE</span>'


def style_plotly(fig: go.Figure, title: str = "", x_title: str = "", y_title: str = "", height: int = 410) -> go.Figure:
    """Apply clean broadcast dark-royal Plotly styling."""
    fig.update_layout(
        title=dict(text=title, font=dict(color="#F8FAFC", size=14.5, family="Montserrat, Inter, Arial")),
        paper_bgcolor="#131B35",
        plot_bgcolor="#0E152B",
        font=dict(color="#CBD5E1", family="Inter, Arial", size=12),
        height=height,
        margin=dict(l=52, r=28, t=52, b=48),
        legend=dict(
            bgcolor="rgba(11, 16, 33, 0.80)",
            bordercolor="rgba(255, 255, 255, 0.10)",
            borderwidth=1,
            font=dict(color="#F8FAFC", size=11),
        ),
        hoverlabel=dict(bgcolor="#0B1021", bordercolor="#EA1A85", font=dict(color="#F8FAFC")),
    )
    fig.update_xaxes(
        title_text=x_title if x_title else None,
        gridcolor="rgba(255, 255, 255, 0.06)",
        zerolinecolor="rgba(255, 255, 255, 0.14)",
        color="#94A3B8",
    )
    fig.update_yaxes(
        title_text=y_title if y_title else None,
        gridcolor="rgba(255, 255, 255, 0.06)",
        zerolinecolor="rgba(255, 255, 255, 0.14)",
        color="#94A3B8",
    )
    return fig


def fmt_num(val: Any, decimals: int = 2, suffix: str = "") -> str:
    if val is None or pd.isna(val):
        return "N/A"
    return f"{float(val):.{decimals}f}{suffix}"
