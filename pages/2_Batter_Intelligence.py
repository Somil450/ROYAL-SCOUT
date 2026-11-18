"""
pages/2_Batter_Intelligence.py
Comprehensive Batting & Pressure Intelligence for ALL 10 Fixed Batters,
including full dataset-derived splits AND verified external T20 career reference.
"""
import os
import sys
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

st.set_page_config(page_title="Batter Intelligence | ROYAL SCOUT", page_icon="🏏", layout="wide")

from analysis.batting_metrics import (
    get_batting_competition_breakdown,
    get_batting_position_breakdown,
    get_batting_season_breakdown,
)
from analysis.constants import COLORS
from analysis.external_career_stats import (
    EXTERNAL_BATTER_STATS,
    EXTERNAL_RETRIEVAL_DATE,
    get_external_batters_df,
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
batters = results["batters"]
bbb_f = results["bbb_filtered"]

render_top_bar("BATTER INTELLIGENCE", audit, active_filters)

# Search & sort bar
sc1, sc2, sc3 = st.columns([2, 1.2, 1])
with sc1:
    search_q = st.text_input("Search Batter", placeholder="Filter by player name...", key="bat_search")
with sc2:
    sort_by = st.selectbox(
        "Sort Leaderboard By",
        options=["Reliability Score", "Runs", "Strike Rate", "Pressure SR", "Average", "Boundary %"],
        index=0,
    )
with sc3:
    st.markdown("<div style='height:27px'></div>", unsafe_allow_html=True)
    ext_export = batters.drop(columns=["score_components"], errors="ignore").merge(
        get_external_batters_df(), on="player_name", how="left"
    )
    csv_bytes = ext_export.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download Full Batter CSV",
        data=csv_bytes,
        file_name="royal_scout_batters_complete.csv",
        mime="text/csv",
        width="stretch",
    )

sort_map = {
    "Reliability Score": "reliability_score",
    "Runs": "runs",
    "Strike Rate": "strike_rate",
    "Pressure SR": "pressure_sr",
    "Average": "average",
    "Boundary %": "boundary_pct",
}
disp_df = batters.copy()
if search_q.strip():
    disp_df = disp_df[disp_df["player_name"].str.contains(search_q.strip(), case=False, na=False)]
disp_df = disp_df.sort_values(by=sort_map[sort_by], ascending=False, na_position="last")

# ── Batter Leaderboard Tabs (Complete Real All-Format Career + Competition BBB) ──
section_header(
    "Shortlist Batter Leaderboards (All 10 Batters)",
    "Complete real career stats across ALL formats & leagues till date + 2022–2026 competition ball-by-ball pressure analytics",
)

t_ext, t_core, t_splits = st.tabs([
    "1. Complete Real Career Stats (All Formats & Leagues)",
    "2. Competition Pack Pressure & Core Stats (2022–2026 BBB)",
    "3. Phase, Chase & Sub-Pressure Splits (2022–2026 BBB)",
])

with t_core:
    st.caption("Calculated strictly from the supplied 2022–2026 IPL & T20I ball-by-ball competition CSV pack (drives Reliability Index).")
    lb_cols = [
        "rank", "player_name", "matches", "innings", "runs", "balls_faced",
        "average", "strike_rate", "fours", "sixes", "boundary_pct", "dot_ball_pct",
        "balls_per_boundary", "dismissals", "not_outs", "highest_score",
        "pressure_balls", "pressure_sr", "pressure_avg", "reliability_score", "reliability_status",
    ]
    lb = disp_df[[c for c in lb_cols if c in disp_df.columns]].copy()
    lb.columns = [
        "Rank", "Player", "BBB Mat", "Inn", "Runs", "BF", "Avg", "SR",
        "4s", "6s", "Bnd%", "Dot%", "BPB", "Dism", "NO", "HS",
        "Pres BF", "Pres SR", "Pres Avg", "Reliability", "Status",
    ]
    st.dataframe(lb, width="stretch", hide_index=True)

with t_splits:
    st.caption("Phase, Pace vs Spin, chase, and match-context pressure splits derived from the 2022–2026 competition ball-by-ball pack.")
    sp_cols = [
        "player_name", "typical_batting_pos", "pace_sr", "pace_avg", "spin_sr", "spin_avg", "top_dismissal_mode",
        "powerplay_sr", "middle_sr", "death_sr",
        "batting_first_sr", "chasing_sr", "successful_chase_sr",
        "normal_sr", "pressure_sr", "pressure_vs_normal_sr_delta",
        "wickets_falling_sr", "high_rrr_sr", "pressure_consistency_pct",
    ]
    sp = disp_df[[c for c in sp_cols if c in disp_df.columns]].copy()
    sp.columns = [
        "Player", "Pos", "Pace SR", "Pace Avg", "Spin SR", "Spin Avg", "Top Dismissal",
        "PP SR", "Mid SR", "Death SR",
        "Bat 1st SR", "Chase SR", "Succ Chase SR",
        "Normal SR", "Pres SR", "SR Δ (P−N)",
        "Wkts-Fall SR", "High-RRR SR", "Pres Cons%",
    ]
    st.dataframe(sp, width="stretch", hide_index=True)

with t_ext:
    st.caption(
        f"Complete verified career statistics across ALL leagues & domestic formats till date "
        f"(Overall T20, IPL, T20I, List A, First-Class — retrieved {EXTERNAL_RETRIEVAL_DATE} from ESPNcricinfo / Wikipedia / CricTracker / ICC)."
    )
    ext_df = get_external_batters_df()
    if search_q.strip():
        ext_df = ext_df[ext_df["player_name"].str.contains(search_q.strip(), case=False, na=False)]
    ext_disp = ext_df[
        ["player_name", "total_senior_matches", "ext_matches", "ext_runs", "ext_avg", "ext_sr", "ext_hs", "ipl_summary", "list_a_summary", "fc_summary"]
    ].rename(
        columns={
            "player_name": "Player",
            "total_senior_matches": "All-Fmt Mat",
            "ext_matches": "T20 Mat",
            "ext_runs": "T20 Runs",
            "ext_avg": "T20 Avg",
            "ext_sr": "T20 SR",
            "ext_hs": "T20 HS",
            "ipl_summary": "IPL Career",
            "list_a_summary": "List A / ODI Career",
            "fc_summary": "First-Class Career",
        }
    )
    st.dataframe(ext_disp, width="stretch", hide_index=True)

# ── Comparative Charts: Pressure vs Normal & Phase SR ─────────────────────────
section_header("Cross-Player Batting Visualizations", "Comparing normal vs. pressure tempo and innings phases")

ch1, ch2 = st.columns(2)
valid_bat = batters[batters["has_data"] == True].copy()  # noqa: E712

with ch1:
    plot_pn = valid_bat.dropna(subset=["normal_sr", "pressure_sr"])
    if len(plot_pn):
        fig_pn = go.Figure()
        fig_pn.add_trace(
            go.Bar(
                name="Normal SR",
                x=plot_pn["player_name"],
                y=plot_pn["normal_sr"],
                marker_color=COLORS["royal_blue"],
                hovertemplate="<b>%{x}</b><br>Normal SR: %{y:.1f}<extra></extra>",
            )
        )
        fig_pn.add_trace(
            go.Bar(
                name="Pressure SR",
                x=plot_pn["player_name"],
                y=plot_pn["pressure_sr"],
                marker_color=COLORS["pink"],
                hovertemplate="<b>%{x}</b><br>Pressure SR: %{y:.1f}<extra></extra>",
            )
        )
        fig_pn.update_layout(barmode="group")
        style_plotly(fig_pn, "Normal vs. Pressure Strike Rate", "Batter", "Strike Rate (runs / 100 balls)", height=400)
        st.plotly_chart(fig_pn, width="stretch")
        st.caption("Pressure SR combines Moderate and High Pressure situations (runs / balls faced × 100).")
    else:
        st.info("Insufficient filtered data for Normal vs. Pressure SR chart.")

with ch2:
    if len(valid_bat):
        fig_ph = go.Figure()
        fig_ph.add_trace(go.Bar(name="Powerplay (1–6)", x=valid_bat["player_name"], y=valid_bat["powerplay_sr"], marker_color="#4265C5"))
        fig_ph.add_trace(go.Bar(name="Middle (7–15)", x=valid_bat["player_name"], y=valid_bat["middle_sr"], marker_color="#7D98E0"))
        fig_ph.add_trace(go.Bar(name="Death (16–20)", x=valid_bat["player_name"], y=valid_bat["death_sr"], marker_color="#F27AA8"))
        fig_ph.update_layout(barmode="group")
        style_plotly(fig_ph, "Innings Stage Strike Rate Breakdown", "Batter", "Strike Rate (runs / 100 balls)", height=400)
        st.plotly_chart(fig_ph, width="stretch")
        st.caption("Phase SR split across Powerplay (overs 1–6), Middle (7–15), and Death (16–20). Blank bars indicate 0 balls in that phase.")

# ── Chasing vs Batting First ───────────────────────────────────────────────────
ch3, ch4 = st.columns(2)
with ch3:
    if len(valid_bat):
        fig_ch = go.Figure()
        fig_ch.add_trace(go.Bar(name="Batting First SR", x=valid_bat["player_name"], y=valid_bat["batting_first_sr"], marker_color="#4265C5"))
        fig_ch.add_trace(go.Bar(name="Chasing SR", x=valid_bat["player_name"], y=valid_bat["chasing_sr"], marker_color="#F27AA8"))
        fig_ch.add_trace(go.Bar(name="Successful Chase SR", x=valid_bat["player_name"], y=valid_bat["successful_chase_sr"], marker_color="#27AE60"))
        fig_ch.update_layout(barmode="group")
        style_plotly(fig_ch, "Batting First vs. Chasing & Successful Chase SR", "Batter", "Strike Rate (runs / 100 balls)", height=380)
        st.plotly_chart(fig_ch, width="stretch")
        st.caption("Successful Chase SR measures batting tempo exclusively in innings 2 wins where batting_team_id == win_team_id.")

with ch4:
    if len(valid_bat):
        fig_ps = go.Figure()
        fig_ps.add_trace(go.Bar(name="vs Pace SR", x=valid_bat["player_name"], y=valid_bat["pace_sr"], marker_color="#3B82F6"))
        fig_ps.add_trace(go.Bar(name="vs Spin SR", x=valid_bat["player_name"], y=valid_bat["spin_sr"], marker_color="#EA1A85"))
        fig_ps.update_layout(barmode="group")
        style_plotly(fig_ps, "Real Matchup Split: vs Pace SR vs. vs Spin SR", "Batter", "Strike Rate (runs / 100 balls)", height=380)
        st.plotly_chart(fig_ps, width="stretch")
        st.caption("Empirically mined from 2022–2026 ball-by-ball `pace_or_spin` matchups — highlights pace-hitters vs spin-destroyers.")

# ── Detailed Individual Batter Profile ─────────────────────────────────────────
section_header("Detailed Batter Scouting Dossier", "Select any of the 10 batters for real career stats, Strong/Weak points, matchups & trajectory")

sel_player = st.selectbox("Select Batter Profile", options=batters["player_name"].tolist(), index=0)
prow = batters[batters["player_name"] == sel_player].iloc[0]
ext_p = EXTERNAL_BATTER_STATS.get(prow["player_name"], {})

avatar = player_avatar_html(prow["player_name"], size=92)
badge = status_badge_html(prow["reliability_status"])
rank_txt = f"#{int(prow['rank'])}" if pd.notna(prow["rank"]) else "N/A"
hs_txt = (
    f"{int(prow['highest_score'])}{'*' if prow.get('highest_score_not_out') else ''}"
    if pd.notna(prow.get("highest_score"))
    else "N/A"
)
teams_txt = ", ".join(prow["teams_list"]) if isinstance(prow.get("teams_list"), list) and prow["teams_list"] else "Not available in supplied dataset."
comps_txt = f"{len(prow['competitions_list'])} competitions" if isinstance(prow.get("competitions_list"), list) and prow["competitions_list"] else "Not available in supplied dataset."
sw_html = render_strengths_weaknesses_html(ext_p.get("strong_points", []), ext_p.get("weak_points_to_work", []))

st.markdown(
    f"""
    <div class="player-card {'data-unavailable' if not prow['has_data'] else 'podium-card-pink'}">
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
            <b>Bio:</b> {prow['nationality']} · {prow['primary_role']} · {prow['batting_style_bio']} · Bowling: {prow['bowling_style_bio']}
          </div>
          <div style="font-size:0.80rem;color:#94A3B8;margin-bottom:6px;">
            <b>Dataset (ID {prow['player_id']}):</b> {teams_txt} · {comps_txt} · {int(prow['matches'])} BBB matches ·
            Pace SR <b>{fmt_num(prow.get('pace_sr'), 1)}</b> · Spin SR <b>{fmt_num(prow.get('spin_sr'), 1)}</b> ·
            Top Dismissal: <b>{prow.get('top_dismissal_mode') or 'N/A'}</b>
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

# Verified Complete All-Format Career Scorecard Table (strictly separated from dataset stats)
if ext_p:
    st.markdown(
        f"##### Complete Real Career Stats — All Formats & Leagues Till Date ({ext_p['total_senior_matches']} Senior Matches · Source: {ext_p['source']})"
    )
    career_tbl = get_player_career_table(prow["player_name"], role="Batter")
    if len(career_tbl):
        st.dataframe(career_tbl, width="stretch", hide_index=True)

if prow["has_data"]:
    m1, m2, m3, m4, m5, m6 = st.columns(6)
    with m1:
        metric_card("Reliability Score", fmt_num(prow["reliability_score"], 1), f"Raw: {fmt_num(prow['raw_reliability_score'], 1)}", accent="pink")
    with m2:
        metric_card("Runs (Inn)", f"{int(prow['runs'])} ({int(prow['innings'])})", f"HS: {hs_txt} · NO: {int(prow['not_outs'])}", accent="blue")
    with m3:
        metric_card("Overall SR / Avg", f"{fmt_num(prow['strike_rate'], 1)}", f"Avg: {fmt_num(prow['average'], 1)}", accent="pink")
    with m4:
        metric_card("Pressure SR", fmt_num(prow["pressure_sr"], 1), f"Δ vs Norm: {fmt_num(prow['pressure_vs_normal_sr_delta'], 1)}", accent="blue")
    with m5:
        metric_card("Pressure Sample", f"{int(prow['pressure_balls'])} balls", f"{int(prow['pressure_innings'])} inn · {int(prow['pressure_runs'])} runs", accent="pink")
    with m6:
        metric_card("Recent 5 Inn SR", fmt_num(prow["recent_5_inn_sr"], 1), f"{int(prow['recent_5_inn_runs'])} runs", accent="blue")

    d1, d2 = st.columns(2)
    with d1:
        pos_df = get_batting_position_breakdown(bbb_f, int(prow["player_id"]))
        st.markdown("##### Batting Position Breakdown (Dataset)")
        if len(pos_df):
            st.dataframe(pos_df.drop(columns=["pos_num"]), width="stretch", hide_index=True)
        else:
            st.info("No batting position records available in current filter.")

        comp_df = get_batting_competition_breakdown(bbb_f, int(prow["player_id"]))
        st.markdown("##### Competition Format Split (IPL vs T20I)")
        if len(comp_df):
            st.dataframe(comp_df, width="stretch", hide_index=True)

    with d2:
        seas_df = get_batting_season_breakdown(bbb_f, int(prow["player_id"]))
        st.markdown("##### Season-Wise Trajectory (Dataset)")
        if len(seas_df):
            fig_s = go.Figure()
            fig_s.add_trace(go.Scatter(x=seas_df["year"], y=seas_df["strike_rate"], mode="lines+markers", name="Overall SR", line=dict(color=COLORS["royal_blue"], width=3)))
            fig_s.add_trace(go.Scatter(x=seas_df["year"], y=seas_df["pressure_sr"], mode="lines+markers", name="Pressure SR", line=dict(color=COLORS["pink"], width=3)))
            style_plotly(fig_s, f"{prow['player_name']} — Yearly Overall vs. Pressure SR", "Year", "Strike Rate", height=320)
            st.plotly_chart(fig_s, width="stretch")
        else:
            st.info("No multi-season data available under active filter.")
else:
    st.warning("Not available in supplied dataset for the active filters.")
