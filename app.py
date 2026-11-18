"""
app.py — ROYAL SCOUT | IPL 2027
Clean, broadcast-grade Rajasthan Royals Pressure Performance Intelligence War Room.
"""
import os
import sys
import pandas as pd
import streamlit as st

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

st.set_page_config(
    page_title="ROYAL SCOUT | IPL 2027 War Room",
    page_icon="👑",
    layout="wide",
    initial_sidebar_state="expanded",
)

from analysis.external_career_stats import EXTERNAL_BATTER_STATS, EXTERNAL_BOWLER_STATS
from ui_components import (
    fmt_num,
    metric_card,
    player_avatar_html,
    render_sidebar_and_filters,
    render_top_bar,
    section_header,
    status_badge_html,
)

base, results, active_filters = render_sidebar_and_filters(show_weight_controls=False)
audit = base["audit"]
batters = results["batters"]
bowlers = results["bowlers"]

render_top_bar("EXECUTIVE WAR ROOM", audit, active_filters)

# Clean Hero Summary Card
st.markdown(
    """
    <div class="player-card podium-card-pink" style="padding:20px 24px;">
      <div style="font-size:0.75rem;font-weight:700;letter-spacing:1.4px;color:#F472B6;text-transform:uppercase;">
        IPL 2027 · RAJASTHAN ROYALS SCOUTING INTELLIGENCE
      </div>
      <h2 style="margin:6px 0 8px 0;font-size:1.58rem;line-height:1.25;">
        Pressure Performance &amp; All-Format Career Scouting Across All <span style="color:#EA1A85;">20 Shortlisted Players</span>
      </h2>
      <p style="font-size:0.92rem;color:#CBD5E1;margin:0;line-height:1.6;">
        <b>ROYAL SCOUT</b> combines empirical ball-by-ball pressure analytics across <b>200,999 audited IPL &amp; T20I deliveries (2022–2026)</b>
        with verified <b>2026 All-Format Career Statistics</b> (Overall T20, IPL, T20I, List A/ODI &amp; First-Class) from ESPNcricinfo &amp; CricTracker —
        delivering transparent Reliability Rankings, Pace-vs-Spin &amp; RHB-vs-LHB matchup splits, universal 20-player comparisons,
        and concrete <b>Strong Points</b> &amp; <b>Weak Points to Work On</b> for every single player.
      </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Clean 5-KPI Telemetry Row
valid_bat = batters[batters["reliability_score"].notna()]
valid_bowl = bowlers[bowlers["reliability_score"].notna()]
top_bat = valid_bat.iloc[0] if len(valid_bat) else None
top_bowl = valid_bowl.iloc[0] if len(valid_bowl) else None

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    metric_card("Matches (BBB)", f"{audit['total_matches_with_bbb']:,}", f"of {audit['total_matches_metadata']:,} metadata", accent="pink")
with c2:
    metric_card("Deliveries Audited", f"{audit['total_deliveries']:,}", f"{audit['total_competitions']} competitions", accent="blue")
with c3:
    metric_card("Shortlist Coverage", "20 / 20", "All-Format Career + 17/20 BBB", accent="pink")
with c4:
    if top_bat is not None:
        metric_card("#1 Pressure Batter", f"{top_bat['reliability_score']:.1f}", f"{top_bat['player_name']}", accent="gold")
    else:
        metric_card("#1 Pressure Batter", "N/A", "No filter match", accent="gold")
with c5:
    if top_bowl is not None:
        metric_card("#1 Pressure Bowler", f"{top_bowl['reliability_score']:.1f}", f"{top_bowl['player_name']}", accent="gold")
    else:
        metric_card("#1 Pressure Bowler", "N/A", "No filter match", accent="gold")

# Championship Top-3 Podiums
section_header("Pressure Reliability Podium — Top 3 Batters & Top 3 Bowlers", "Empirical 2022–2026 Ball-by-Ball Model")

p_col1, p_col2 = st.columns(2)


def _podium_styles(rank_num: int):
    if rank_num == 1:
        return "podium-card-gold", "rank-badge-gold", "#F5C542"
    if rank_num == 2:
        return "podium-card-pink", "rank-badge-pink", "#EA1A85"
    return "podium-card-blue", "", "#3B82F6"


with p_col1:
    st.markdown("##### Top 3 Batters Under Pressure")
    for _, row in valid_bat.head(3).iterrows():
        rk = int(row["rank"])
        card_cls, badge_cls, ring = _podium_styles(rk)
        avatar = player_avatar_html(row["player_name"], size=58, ring_color=ring)
        badge = status_badge_html(row["reliability_status"])
        ext = EXTERNAL_BATTER_STATS.get(row["player_name"], {})
        st.markdown(
            f"""
            <div class="player-card {card_cls}" style="padding:14px 16px;">
              <div style="display:flex;align-items:center;gap:14px;">
                <div class="rank-badge {badge_cls}">#{rk}</div>
                {avatar}
                <div style="flex:1;min-width:0;">
                  <div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;">
                    <span style="font-family:Montserrat,sans-serif;font-size:1.02rem;font-weight:800;color:#F8FAFC;">{row['player_name']}</span>
                    {badge}
                  </div>
                  <div style="font-size:0.82rem;color:#CBD5E1;margin-top:4px;">
                    Index <b style="color:{ring};">{row['reliability_score']:.1f}</b> ·
                    Pres SR <b>{fmt_num(row['pressure_sr'], 1)}</b> ·
                    Pres Avg <b>{fmt_num(row['pressure_avg'], 1)}</b> ·
                    {int(row['pressure_balls'])}b ({int(row['pressure_innings'])} inn)
                  </div>
                  <div style="font-size:0.76rem;color:#94A3B8;margin-top:3px;">
                    All-Format Career: {ext.get('total_senior_matches', 'N/A')} matches · T20 {ext.get('ext_runs', 0):,} runs @ SR {ext.get('ext_sr', 'N/A')}
                  </div>
                </div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

with p_col2:
    st.markdown("##### Top 3 Bowlers Under Pressure")
    for _, row in valid_bowl.head(3).iterrows():
        rk = int(row["rank"])
        card_cls, badge_cls, ring = _podium_styles(rk)
        avatar = player_avatar_html(row["player_name"], size=58, ring_color=ring)
        badge = status_badge_html(row["reliability_status"])
        ext = EXTERNAL_BOWLER_STATS.get(row["player_name"], {})
        st.markdown(
            f"""
            <div class="player-card {card_cls}" style="padding:14px 16px;">
              <div style="display:flex;align-items:center;gap:14px;">
                <div class="rank-badge {badge_cls}">#{rk}</div>
                {avatar}
                <div style="flex:1;min-width:0;">
                  <div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;">
                    <span style="font-family:Montserrat,sans-serif;font-size:1.02rem;font-weight:800;color:#F8FAFC;">{row['player_name']}</span>
                    {badge}
                  </div>
                  <div style="font-size:0.82rem;color:#CBD5E1;margin-top:4px;">
                    Index <b style="color:{ring};">{row['reliability_score']:.1f}</b> ·
                    Pres Econ <b>{fmt_num(row['pressure_econ'], 2)}</b> ·
                    Pres Wkts <b>{int(row['pressure_wickets'])}</b> ·
                    {int(row['pressure_balls'])}b ({int(row['pressure_spells'])} spells)
                  </div>
                  <div style="font-size:0.76rem;color:#94A3B8;margin-top:3px;">
                    All-Format Career: {ext.get('total_senior_matches', 'N/A')} matches · T20 {ext.get('ext_wickets', 0)} wkts @ Econ {ext.get('ext_econ', 'N/A')}
                  </div>
                </div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# Quick Navigation Grid
section_header("Intelligence Modules", "7 interactive scouting & analytics views")

nav_rows = [
    ("pages/1_Command_Centre.py", "1. Command Centre", "Executive KPIs, Reliability leaderboards, pressure distribution & 20-player dataset coverage audit."),
    ("pages/2_Batter_Intelligence.py", "2. Batter Intelligence", "All 10 batters: complete dataset metrics, Pace vs Spin splits, exact 2026 career tables, Strong Points & Weak Points to Work On."),
    ("pages/3_Bowler_Intelligence.py", "3. Bowler Intelligence", "All 10 bowlers: economy/wicket splits, vs RHB/LHB matchups, exact 2026 career tables, Strong Points & Weak Points to Work On."),
    ("pages/4_Pressure_Lab.py", "4. Pressure Lab", "Normal vs Pressure quadrant scatters, RRR × Wickets heatmaps, over-by-over pressure incidence & pure High-Pressure rankings."),
    ("pages/5_Player_Comparison.py", "5. Player Comparison", "Compare ANY 2–20 players simultaneously across All-Format Real Careers, Pressure Radar, Matchups & Strong/Weak Points."),
    ("pages/6_Scouting_Board.py", "6. Final Scouting Board", "Top 10 Batters & Bowlers scouting dossiers with live weight sliders, Strong/Weak coaching cards & WHY WE PICK blueprints."),
    ("pages/7_Methodology.py", "7. Methodology & Audit", "Empirical CSV audit, exact cricket formulas, Empirical Bayes shrinkage curve & 5-scenario weight sensitivity."),
]

col_a, col_b = st.columns(2)
for i, (page_path, title, desc) in enumerate(nav_rows):
    with (col_a if i % 2 == 0 else col_b):
        st.markdown(
            f"""
            <div class="insight-box" style="margin-bottom:6px;border-left-color:{'#EA1A85' if i % 2 == 0 else '#3B82F6'};">
              <div style="font-family:Montserrat,sans-serif;font-weight:700;color:#F8FAFC;font-size:0.94rem;">{title}</div>
              <div style="font-size:0.81rem;color:#94A3B8;margin-top:3px;line-height:1.45;">{desc}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.page_link(page_path, label=f"Open {title} →", width="stretch")

# Featured Showcase Video Player + Download (Ready for Google Drive / Social Submission)
VIDEO_PATH = os.path.join(ROOT, "reports", "generated_reports", "ROYAL_SCOUT_IPL2027_Journey.mp4")
if os.path.exists(VIDEO_PATH) and os.path.getsize(VIDEO_PATH) > 10_000:
    section_header("ROYAL SCOUT — War-Room Journey Video", "1080p Narrated Showcase · Ready to Watch or Download for Submission")
    v_col, info_col = st.columns([1.8, 1.0])
    with v_col:
        st.video(VIDEO_PATH)
    with info_col:
        st.markdown(
            """
            <div class="player-card podium-card-pink" style="padding:18px 20px;">
              <div style="font-size:0.74rem;font-weight:800;letter-spacing:1.2px;color:#F472B6;text-transform:uppercase;">
                OFFICIAL SUBMISSION REEL · 1080P HD
              </div>
              <h4 style="margin:6px 0 8px 0;">Inside the ROYAL SCOUT War Room</h4>
              <p style="font-size:0.84rem;color:#CBD5E1;line-height:1.55;margin-bottom:12px;">
                A narrated 6-scene walkthrough covering our 200,999-ball data audit, Match-Context Pressure Engine,
                Empirical Bayes shrinkage, top IPL 2027 batter &amp; bowler picks (Karun Nair, Shimron Hetmyer,
                Kamindu Mendis, Wanindu Hasaranga, Deepak Chahar, Sonny Baker), and live platform tour.
              </p>
              <div style="font-size:0.78rem;color:#FCD34D;margin-bottom:10px;">
                Ready to upload to Google Drive, LinkedIn, Instagram Reels, or YouTube (@rajasthanroyals · @unstop.world).
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with open(VIDEO_PATH, "rb") as vf:
            st.download_button(
                "⬇ Download Journey Video (MP4)",
                data=vf.read(),
                file_name="ROYAL_SCOUT_IPL2027_Journey.mp4",
                mime="video/mp4",
                width="stretch",
            )
