"""
pages/3_Bowler_Intelligence.py
Comprehensive Bowling & Pressure Intelligence for ALL 10 Fixed Bowlers,
including full dataset-derived splits AND verified external T20 career stats.
"""
import os
import sys
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

st.set_page_config(page_title="Bowler Intelligence | ROYAL SCOUT", page_icon="🎯", layout="wide")

from analysis.bowling_metrics import (
    get_bowling_phase_breakdown,
    get_bowling_season_breakdown,
)
from analysis.constants import COLORS
from analysis.external_career_stats import (
    EXTERNAL_BOWLER_STATS,
    EXTERNAL_RETRIEVAL_DATE,
    get_external_bowlers_df,
    get_player_career_table,
)
from ui_components import (
    fmt_num,
    metric_card,
    player_avatar_html,
    render_sidebar_and_filters,
    render_strengths_weaknesses_html,
    render_top_bar,
    section_header,
    status_badge_html,
    style_plotly,
)

base, results, active_filters = render_sidebar_and_filters(show_weight_controls=False)
audit = base["audit"]
bowlers = results["bowlers"]
bbb_f = results["bbb_filtered"]

render_top_bar("BOWLER INTELLIGENCE", audit, active_filters)

# Search, Sort, CSV export
sc1, sc2, sc3 = st.columns([2, 1.2, 1])
with sc1:
    search_q = st.text_input("Search Bowler", placeholder="Filter by player name...", key="bowl_search")
with sc2:
    sort_by = st.selectbox(
        "Sort Leaderboard By",
        options=["Reliability Score", "Wickets", "Economy (Best First)", "Pressure Economy (Best First)", "Dot-Ball %", "Boundary Prevention"],
        index=0,
    )
with sc3:
    st.markdown("<div style='height:27px'></div>", unsafe_allow_html=True)
    ext_export = bowlers.drop(columns=["score_components"], errors="ignore").merge(
        get_external_bowlers_df(), on="player_name", how="left"
    )
    csv_bytes = ext_export.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download Full Bowler CSV",
        data=csv_bytes,
        file_name="royal_scout_bowlers_complete.csv",
        mime="text/csv",
        width="stretch",
    )

sort_cfg = {
    "Reliability Score": ("reliability_score", False),
    "Wickets": ("wickets", False),
    "Economy (Best First)": ("economy", True),
    "Pressure Economy (Best First)": ("pressure_econ", True),
    "Dot-Ball %": ("dot_ball_pct", False),
    "Boundary Prevention": ("boundary_prevention", False),
}
col_s, asc_s = sort_cfg[sort_by]
disp_df = bowlers.copy()
if search_q.strip():
    disp_df = disp_df[disp_df["player_name"].str.contains(search_q.strip(), case=False, na=False)]
disp_df = disp_df.sort_values(by=col_s, ascending=asc_s, na_position="last")

# ── Bowler Leaderboard Tabs (Complete Real All-Format Career + Competition BBB) ──
section_header(
    "Shortlist Bowler Leaderboards (All 10 Bowlers)",
    "Complete real career stats across ALL formats & leagues till date + 2022–2026 competition ball-by-ball pressure analytics",
)

t_ext, t_core, t_splits = st.tabs([
    "1. Complete Real Career Stats (All Formats & Leagues)",
    "2. Competition Pack Pressure & Core Stats (2022–2026 BBB)",
    "3. Phase, Defending & Pressure Splits (2022–2026 BBB)",
])

with t_core:
    st.caption("Calculated strictly from the supplied 2022–2026 IPL & T20I ball-by-ball competition CSV pack (drives Reliability Index).")
    lb_cols = [
        "rank", "player_name", "matches", "bowling_innings", "overs",
        "runs_conceded", "wickets", "economy", "bowling_avg", "bowling_sr",
        "dot_ball_pct", "boundary_prevention", "wickets_per_match",
        "multi_wicket_spells_2plus", "multi_wicket_spells_3plus",
        "pressure_balls", "pressure_econ", "pressure_wickets",
        "reliability_score", "reliability_status",
    ]
    lb = disp_df[[c for c in lb_cols if c in disp_df.columns]].copy()
    lb.columns = [
        "Rank", "Player", "BBB Mat", "Spells", "Overs", "Runs", "Wkts",
        "Econ", "Avg", "SR", "Dot%", "Bnd Prev%", "Wkt/Mat", "2+w", "3+w",
        "Pres Balls", "Pres Econ", "Pres Wkts", "Reliability", "Status",
    ]
    st.dataframe(lb, width="stretch", hide_index=True)

with t_splits:
    st.caption("Phase, vs RHB/LHB matchup, target-defending, and pressure splits derived from the 2022–2026 competition ball-by-ball pack.")
    sp_cols = [
        "player_name", "vs_rhb_econ", "vs_rhb_wickets", "vs_lhb_econ", "vs_lhb_wickets",
        "powerplay_econ", "powerplay_wickets",
        "middle_econ", "middle_wickets", "death_econ", "death_wickets",
        "defending_econ", "normal_econ", "pressure_econ",
        "econ_delta_normal_minus_pressure", "pressure_consistency_pct",
    ]
    sp = disp_df[[c for c in sp_cols if c in disp_df.columns]].copy()
    sp.columns = [
        "Player", "vs RHB Econ", "vs RHB W", "vs LHB Econ", "vs LHB W",
        "PP Econ", "PP W", "Mid Econ", "Mid W",
        "Death Econ", "Death W", "Defend Econ",
        "Norm Econ", "Pres Econ", "Econ Δ (N−P)", "Pres Cons%",
    ]
    st.dataframe(sp, width="stretch", hide_index=True)

with t_ext:
    st.caption(
        f"Complete verified career statistics across ALL leagues & domestic formats till date "
        f"(Overall T20, IPL, T20I, List A/ODI, First-Class — retrieved {EXTERNAL_RETRIEVAL_DATE} from ESPNcricinfo / Wikipedia / CricTracker / ICC)."
    )
    ext_df = get_external_bowlers_df()
    if search_q.strip():
        ext_df = ext_df[ext_df["player_name"].str.contains(search_q.strip(), case=False, na=False)]
    ext_disp = ext_df[
        ["player_name", "total_senior_matches", "ext_matches", "ext_wickets", "ext_avg", "ext_econ", "ext_bbi", "ipl_summary", "list_a_summary", "fc_summary"]
    ].rename(
        columns={
            "player_name": "Player",
            "total_senior_matches": "All-Fmt Mat",
            "ext_matches": "T20 Mat",
            "ext_wickets": "T20 Wkts",
            "ext_avg": "T20 Avg",
            "ext_econ": "T20 Econ",
            "ext_bbi": "T20 BBI",
            "ipl_summary": "IPL Career",
            "list_a_summary": "List A / ODI Career",
            "fc_summary": "First-Class Career",
        }
    )
    st.dataframe(ext_disp, width="stretch", hide_index=True)

# ── Cross-Player Bowling Charts ────────────────────────────────────────────────
section_header("Cross-Player Bowling Visualizations", "Containment, death-over control, and pressure impact")

valid_bowl = bowlers[bowlers["has_data"] == True].copy()  # noqa: E712
c1, c2 = st.columns(2)

with c1:
    plot_ep = valid_bowl.dropna(subset=["normal_econ", "pressure_econ"])
    if len(plot_ep):
        fig_ep = go.Figure()
        fig_ep.add_trace(go.Bar(name="Normal Economy", x=plot_ep["player_name"], y=plot_ep["normal_econ"], marker_color=COLORS["royal_blue"]))
        fig_ep.add_trace(go.Bar(name="Pressure Economy", x=plot_ep["player_name"], y=plot_ep["pressure_econ"], marker_color=COLORS["pink"]))
        fig_ep.update_layout(barmode="group")
        style_plotly(fig_ep, "Normal vs. Pressure Economy Rate (Lower = Better)", "Bowler", "Economy Rate (runs / over)", height=400)
        st.plotly_chart(fig_ep, width="stretch")
        st.caption("Bowlers whose pink bar sits below or near their blue bar hold nerve best under pressure.")
    else:
        st.info("Insufficient filtered data for Economy comparison.")

with c2:
    if len(valid_bowl):
        fig_ph = go.Figure()
        fig_ph.add_trace(go.Bar(name="Powerplay (1–6)", x=valid_bowl["player_name"], y=valid_bowl["powerplay_econ"], marker_color="#4265C5"))
        fig_ph.add_trace(go.Bar(name="Middle (7–15)", x=valid_bowl["player_name"], y=valid_bowl["middle_econ"], marker_color="#7D98E0"))
        fig_ph.add_trace(go.Bar(name="Death (16–20)", x=valid_bowl["player_name"], y=valid_bowl["death_econ"], marker_color="#F27AA8"))
        fig_ph.update_layout(barmode="group")
        style_plotly(fig_ph, "Phase-Wise Bowling Economy (Powerplay / Middle / Death)", "Bowler", "Economy Rate (runs / over)", height=400)
        st.plotly_chart(fig_ph, width="stretch")
        st.caption("Blank phase bars indicate the bowler has not bowled legal deliveries in that innings stage.")

c3, c4 = st.columns(2)
with c3:
    if len(valid_bowl):
        fig_dp = go.Figure()
        fig_dp.add_trace(go.Bar(name="Pressure Dot-Ball %", x=valid_bowl["player_name"], y=valid_bowl["pressure_dot_pct"], marker_color="#4265C5"))
        fig_dp.add_trace(go.Bar(name="Boundary Prevention %", x=valid_bowl["player_name"], y=valid_bowl["pressure_boundary_prevention"], marker_color="#27AE60"))
        fig_dp.update_layout(barmode="group")
        style_plotly(fig_dp, "Pressure Dot-Ball % & Boundary Prevention %", "Bowler", "Percentage (%)", height=380)
        st.plotly_chart(fig_dp, width="stretch")
        st.caption("Boundary Prevention = 100% − (% of legal pressure deliveries hit for 4 or 6).")

with c4:
    if len(valid_bowl):
        fig_rl = go.Figure()
        fig_rl.add_trace(go.Bar(name="vs RHB Econ", x=valid_bowl["player_name"], y=valid_bowl["vs_rhb_econ"], marker_color="#3B82F6"))
        fig_rl.add_trace(go.Bar(name="vs LHB Econ", x=valid_bowl["player_name"], y=valid_bowl["vs_lhb_econ"], marker_color="#EA1A85"))
        fig_rl.update_layout(barmode="group")
        style_plotly(fig_rl, "Real Matchup Split: Economy vs. RHB vs. LHB (Lower = Better)", "Bowler", "Economy Rate (runs / over)", height=380)
        st.plotly_chart(fig_rl, width="stretch")
        st.caption("Empirically mined from 2022–2026 ball-by-ball `batting_type` matchups — highlights handedness strengths & weaknesses.")

# ── Detailed Individual Bowler Profile ─────────────────────────────────────────
section_header("Detailed Bowler Scouting Dossier", "Real career stats, Strong/Weak points, RHB/LHB matchups & dataset telemetry for all 10 bowlers")

sel_player = st.selectbox("Select Bowler Profile", options=bowlers["player_name"].tolist(), index=0)
prow = bowlers[bowlers["player_name"] == sel_player].iloc[0]
ext_w = EXTERNAL_BOWLER_STATS.get(prow["player_name"], {})

avatar = player_avatar_html(prow["player_name"], size=92)
badge = status_badge_html(prow["reliability_status"])
rank_txt = f"#{int(prow['rank'])}" if pd.notna(prow["rank"]) else "N/A"
teams_txt = ", ".join(prow["teams_list"]) if isinstance(prow.get("teams_list"), list) and prow["teams_list"] else "Not available in supplied dataset."
comps_txt = f"{len(prow['competitions_list'])} competitions" if isinstance(prow.get("competitions_list"), list) and prow["competitions_list"] else "Squad entry only / 0 matches in BBB"
sw_html = render_strengths_weaknesses_html(ext_w.get("strong_points", []), ext_w.get("weak_points_to_work", []))

st.markdown(
    f"""
    <div class="player-card {'data-unavailable' if not prow['has_data'] else 'podium-card-blue'}">
      <div style="display:flex;flex-wrap:wrap;gap:18px;align-items:center;">
        <div style="text-align:center;">
          {avatar}
          <div style="margin-top:8px;"><span class="rank-badge {'rank-badge-gold' if rank_txt=='#1' else ('rank-badge-na' if rank_txt=='N/A' else '')}">{rank_txt}</span></div>
        </div>
        <div style="flex:1;min-width:260px;">
          <div style="display:flex;flex-wrap:wrap;align-items:center;gap:9px;margin-bottom:5px;">
            <h3 style="margin:0;">{prow['player_name']}</h3>
            <span class="role-chip">{prow['role_suitability']}</span>
            {badge}
          </div>
          <div style="font-size:0.83rem;color:#E2E8F0;margin-bottom:4px;">
            <b>Bio:</b> {prow['nationality']} · {prow['primary_role']} · Bowling: {prow['bowling_style_bio']} · Batting: {prow['batting_style_bio']}
          </div>
          <div style="font-size:0.80rem;color:#94A3B8;margin-bottom:6px;">
            <b>Dataset (ID {prow['player_id']}):</b> {teams_txt} · {comps_txt} · {int(prow['matches'])} BBB matches ·
            vs RHB <b>{fmt_num(prow.get('vs_rhb_econ'), 2)}</b> ({int(prow.get('vs_rhb_wickets', 0))}w) ·
            vs LHB <b>{fmt_num(prow.get('vs_lhb_econ'), 2)}</b> ({int(prow.get('vs_lhb_wickets', 0))}w)
          </div>
          <div class="why-pick-box">
            <div class="why-pick-title">Why We Choose {prow['player_name']} — IPL 2027 Tactical Verdict</div>
            {prow['selection_justification']}<br/>
            <span style="font-size:0.76rem;color:#FCD34D;"><b>Sample Notice:</b> {prow['sample_warning']}</span>
          </div>
        </div>
      </div>
      {sw_html}
    </div>
    """,
    unsafe_allow_html=True,
)

# Verified Complete All-Format Career Scorecard Table (shown for ALL 10 bowlers including 0-BBB squad players!)
if ext_w:
    st.markdown(
        f"##### Complete Real Career Stats — All Formats & Leagues Till Date ({ext_w['total_senior_matches']} Senior Matches · Source: {ext_w['source']})"
    )
    career_tbl = get_player_career_table(prow["player_name"], role="Bowler")
    if len(career_tbl):
        st.dataframe(career_tbl, width="stretch", hide_index=True)

if prow["has_data"]:
    m1, m2, m3, m4, m5, m6 = st.columns(6)
    with m1:
        metric_card("Reliability Score", fmt_num(prow["reliability_score"], 1), f"Raw: {fmt_num(prow['raw_reliability_score'], 1)}", accent="pink")
    with m2:
        metric_card("Wickets (Spells)", f"{int(prow['wickets'])} ({int(prow['bowling_innings'])})", f"2+w: {int(prow['multi_wicket_spells_2plus'])} · 3+w: {int(prow['multi_wicket_spells_3plus'])}", accent="blue")
    with m3:
        metric_card("Overall Econ / Avg", fmt_num(prow["economy"], 2), f"Avg: {fmt_num(prow['bowling_avg'], 1)} · SR: {fmt_num(prow['bowling_sr'], 1)}", accent="pink")
    with m4:
        metric_card("Pressure Econ", fmt_num(prow["pressure_econ"], 2), f"Δ(Norm−Pres): {fmt_num(prow['econ_delta_normal_minus_pressure'], 2)}", accent="blue")
    with m5:
        metric_card("Pressure Sample", f"{int(prow['pressure_balls'])} balls", f"{int(prow['pressure_spells'])} spells · {int(prow['pressure_wickets'])} wkts", accent="pink")
    with m6:
        metric_card("Defending Econ", fmt_num(prow["defending_econ"], 2), f"{int(prow['defending_wickets'])} wkts ({int(prow['defending_balls'])}b)", accent="blue")

    d1, d2 = st.columns(2)
    with d1:
        st.markdown("##### Phase-Wise Bowling Breakdown (Dataset)")
        ph_df = get_bowling_phase_breakdown(bbb_f, int(prow["player_id"]))
        st.dataframe(ph_df, width="stretch", hide_index=True)

    with d2:
        st.markdown("##### Season-Wise Bowling Economy Trend (Dataset)")
        seas_df = get_bowling_season_breakdown(bbb_f, int(prow["player_id"]))
        if len(seas_df):
            fig_s = go.Figure()
            fig_s.add_trace(go.Scatter(x=seas_df["year"], y=seas_df["economy"], mode="lines+markers", name="Overall Econ", line=dict(color=COLORS["royal_blue"], width=3)))
            fig_s.add_trace(go.Scatter(x=seas_df["year"], y=seas_df["pressure_econ"], mode="lines+markers", name="Pressure Econ", line=dict(color=COLORS["pink"], width=3)))
            style_plotly(fig_s, f"{prow['player_name']} — Yearly Overall vs. Pressure Economy", "Year", "Economy Rate (rpo)", height=310)
            st.plotly_chart(fig_s, width="stretch")
        else:
            st.info("No multi-season bowling data available under active filter.")
else:
    st.warning(
        f"Dataset Ball-by-Ball Status: {prow['player_name']} appears in squad metadata ({teams_txt}) "
        "with 0 ball-by-ball deliveries bowled in the supplied 2022–2026 CSVs. "
        "Verified external T20/Domestic career stats are displayed separately above for scouting context."
    )
