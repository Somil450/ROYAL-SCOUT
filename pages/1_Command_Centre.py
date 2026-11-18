"""
pages/1_Command_Centre.py
Executive Command Centre for ROYAL SCOUT | IPL 2027.
"""
import os
import sys
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

st.set_page_config(page_title="Command Centre | ROYAL SCOUT", page_icon="👑", layout="wide")

from analysis.constants import COLORS
from ui_components import (
    fmt_num,
    metric_card,
    render_sidebar_and_filters,
    render_top_bar,
    section_header,
    style_plotly,
)

base, results, active_filters = render_sidebar_and_filters(show_weight_controls=False)
audit = base["audit"]
registry = base["registry"]
batters = results["batters"]
bowlers = results["bowlers"]
pres_sum = results["pressure_summary"]
bbb_f = results["bbb_filtered"]

render_top_bar("COMMAND CENTRE", audit, active_filters)

# ── KPI Row 1: Dataset Scope ───────────────────────────────────────────────────
r1 = st.columns(4)
with r1[0]:
    metric_card("Matches Analysed", f"{bbb_f['match_id'].nunique():,}", f"{audit['total_matches_with_bbb']:,} total in BBB", accent="pink")
with r1[1]:
    metric_card("Deliveries Analysed", f"{len(bbb_f):,}", f"{audit['earliest_date']} – {audit['latest_date']}", accent="blue")
with r1[2]:
    comps_active = bbb_f["comp_id"].nunique() if "comp_id" in bbb_f.columns else audit["total_competitions"]
    metric_card("Competitions", f"{comps_active:,}", f"{audit['ipl_competitions_count']} IPL · {audit['total_competitions'] - audit['ipl_competitions_count']} T20I/T20", accent="pink")
with r1[3]:
    metric_card("Players Evaluated", "20 Fixed", f"{audit['total_players']:,} players in full dataset", accent="blue")

# ── KPI Row 2: Shortlist Highlights ────────────────────────────────────────────
valid_bat = batters[batters["reliability_score"].notna()]
valid_bowl = bowlers[bowlers["reliability_score"].notna()]
top_bat = valid_bat.iloc[0] if len(valid_bat) else None
top_bowl = valid_bowl.iloc[0] if len(valid_bowl) else None

r2 = st.columns(4)
with r2[0]:
    metric_card("Selected Batters", f"{len(batters)}", f"{len(valid_bat)} with pressure data", accent="blue")
with r2[1]:
    metric_card("Selected Bowlers", f"{len(bowlers)}", f"{len(valid_bowl)} with pressure data", accent="pink")
with r2[2]:
    if top_bat is not None:
        metric_card(
            "Highest Batter Reliability",
            f"{top_bat['reliability_score']:.1f}",
            f"{top_bat['player_name']} ({int(top_bat['pressure_balls'])} pres balls)",
            accent="pink",
        )
    else:
        metric_card("Highest Batter Reliability", "N/A", "No matching data", accent="pink")
with r2[3]:
    if top_bowl is not None:
        metric_card(
            "Highest Bowler Reliability",
            f"{top_bowl['reliability_score']:.1f}",
            f"{top_bowl['player_name']} ({int(top_bowl['pressure_balls'])} pres balls)",
            accent="blue",
        )
    else:
        metric_card("Highest Bowler Reliability", "N/A", "No matching data", accent="blue")

# ── Reliability Index Overview Charts ──────────────────────────────────────────
section_header("Reliability Index Leaderboard Overview", "Sample-adjusted 0–100 Pressure Reliability Scores")

c_left, c_right = st.columns(2)

with c_left:
    bat_plot = valid_bat.sort_values("reliability_score", ascending=True)
    if len(bat_plot):
        colors_b = [
            COLORS["pink"] if not prov else COLORS["warning"]
            for prov in bat_plot["is_provisional"]
        ]
        fig_bat = go.Figure(
            go.Bar(
                x=bat_plot["reliability_score"],
                y=bat_plot["player_name"],
                orientation="h",
                marker=dict(color=colors_b, line=dict(color="#35415D", width=1)),
                text=[f"{s:.1f}" for s in bat_plot["reliability_score"]],
                textposition="outside",
                textfont=dict(color="#FFFFFF", size=11),
                customdata=bat_plot[["pressure_sr", "pressure_balls", "pressure_innings", "reliability_status"]],
                hovertemplate=(
                    "<b>%{y}</b><br>Reliability Score: %{x:.1f}/100<br>"
                    "Pressure SR: %{customdata[0]:.1f}<br>"
                    "Pressure Sample: %{customdata[1]} balls (%{customdata[2]} inn)<br>"
                    "Status: %{customdata[3]}<extra></extra>"
                ),
            )
        )
        style_plotly(fig_bat, "Batter Pressure Reliability Index (0–100)", "Reliability Score (0–100)", "", height=410)
        fig_bat.update_xaxes(range=[0, 100])
        st.plotly_chart(fig_bat, width="stretch")
        st.caption("Pink = Reliable sample (≥60 pressure balls); Amber = Provisional / low sample. Players with 0 pressure balls are excluded.")
    else:
        st.info("No batter pressure records match the current filter selection.")

with c_right:
    bowl_plot = valid_bowl.sort_values("reliability_score", ascending=True)
    if len(bowl_plot):
        colors_w = [
            COLORS["royal_blue"] if not prov else COLORS["warning"]
            for prov in bowl_plot["is_provisional"]
        ]
        fig_bowl = go.Figure(
            go.Bar(
                x=bowl_plot["reliability_score"],
                y=bowl_plot["player_name"],
                orientation="h",
                marker=dict(color=colors_w, line=dict(color="#35415D", width=1)),
                text=[f"{s:.1f}" for s in bowl_plot["reliability_score"]],
                textposition="outside",
                textfont=dict(color="#FFFFFF", size=11),
                customdata=bowl_plot[["pressure_econ", "pressure_wickets", "pressure_balls", "reliability_status"]],
                hovertemplate=(
                    "<b>%{y}</b><br>Reliability Score: %{x:.1f}/100<br>"
                    "Pressure Econ: %{customdata[0]:.2f} rpo<br>"
                    "Pressure Wickets: %{customdata[1]} (%{customdata[2]} balls)<br>"
                    "Status: %{customdata[3]}<extra></extra>"
                ),
            )
        )
        style_plotly(fig_bowl, "Bowler Pressure Reliability Index (0–100)", "Reliability Score (0–100)", "", height=410)
        fig_bowl.update_xaxes(range=[0, 100])
        st.plotly_chart(fig_bowl, width="stretch")
        st.caption("Royal Blue = Reliable sample (≥60 legal pressure balls); Amber = Provisional. Chama Milind, Shivam Shukla & Naman Tiwari have 0 deliveries in dataset.")
    else:
        st.info("No bowler pressure records match the current filter selection.")

# ── Pressure Distribution & Sample Reliability Map ─────────────────────────────
section_header("Dataset Pressure Profile & Sample-Size Reliability", "Distinguishing match leverage from raw volume")

p1, p2 = st.columns([1.05, 1.35])
with p1:
    fig_dist = go.Figure()
    fig_dist.add_trace(
        go.Bar(
            name="Share of Deliveries (%)",
            x=pres_sum["pressure_category"],
            y=pres_sum["share_pct"],
            marker_color=[COLORS["royal_blue"], COLORS["warning"], COLORS["pink"]],
            text=[f"{v:.1f}%" for v in pres_sum["share_pct"]],
            textposition="outside",
            textfont=dict(color="#FFFFFF"),
            hovertemplate="<b>%{x}</b><br>Share: %{y:.2f}%<br><extra></extra>",
        )
    )
    style_plotly(fig_dist, "Delivery Split by Match Pressure Tier", "Pressure Category", "Share of Deliveries (%)", height=370)
    fig_dist.update_yaxes(range=[0, max(65, float(pres_sum["share_pct"].max()) + 12) if len(pres_sum) else 70])
    st.plotly_chart(fig_dist, width="stretch")
    st.caption("High Pressure deliveries exhibit a markedly higher wicket rate (lower balls/wicket) than Normal deliveries.")

with p2:
    # Combined Sample-size vs Reliability scatter for all ranked players
    scat_rows = []
    for _, r in valid_bat.iterrows():
        scat_rows.append(
            {
                "Player": r["player_name"],
                "Role": "Batter",
                "Pressure Balls": int(r["pressure_balls"]),
                "Reliability Score": float(r["reliability_score"]),
                "Raw Score": float(r["raw_reliability_score"]),
                "Status": r["reliability_status"],
            }
        )
    for _, r in valid_bowl.iterrows():
        scat_rows.append(
            {
                "Player": r["player_name"],
                "Role": "Bowler",
                "Pressure Balls": int(r["pressure_balls"]),
                "Reliability Score": float(r["reliability_score"]),
                "Raw Score": float(r["raw_reliability_score"]),
                "Status": r["reliability_status"],
            }
        )
    scat_df = pd.DataFrame(scat_rows)
    if len(scat_df):
        fig_sc = px.scatter(
            scat_df,
            x="Pressure Balls",
            y="Reliability Score",
            color="Role",
            text="Player",
            size="Pressure Balls",
            size_max=28,
            color_discrete_map={"Batter": COLORS["pink"], "Bowler": COLORS["royal_blue"]},
            hover_data=["Raw Score", "Status"],
        )
        fig_sc.update_traces(textposition="top center", textfont=dict(size=10, color="#FFFFFF"))
        fig_sc.add_vline(x=60, line_dash="dash", line_color="#F39C12", annotation_text="Reliable Threshold (60 balls)", annotation_font_color="#F8C471")
        style_plotly(
            fig_sc,
            "Sample Size vs. Reliability Index (All Ranked Candidates)",
            "Pressure Deliveries (Balls)",
            "Sample-Adjusted Reliability Index (0–100)",
            height=370,
        )
        st.plotly_chart(fig_sc, width="stretch")
        st.caption("Empirical Bayes shrinkage pulls tiny samples (left of dashed line) toward the 38-point prior to prevent small-sample inflation.")

# ── Executive Insights ─────────────────────────────────────────────────────────
section_header("Key Analytical Findings", "Automatically derived from current dataset metrics")

ins_cols = st.columns(3)
with ins_cols[0]:
    if top_bat is not None:
        st.markdown(
            f"""
            <div class="insight-box" style="border-left-color:#F27AA8;">
              <div style="font-weight:700;color:#FFFFFF;">Top Batting Performer</div>
              <p style="font-size:0.86rem;margin-top:6px;">
                <b>{top_bat['player_name']}</b> leads the batting index at <b>{top_bat['reliability_score']:.1f}/100</b>
                with a Pressure SR of <b>{fmt_num(top_bat['pressure_sr'], 1)}</b> and Pressure Avg of
                <b>{fmt_num(top_bat['pressure_avg'], 1)}</b> across {int(top_bat['pressure_balls'])} pressure balls
                ({int(top_bat['pressure_innings'])} innings).
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
with ins_cols[1]:
    if top_bowl is not None:
        st.markdown(
            f"""
            <div class="insight-box" style="border-left-color:#4265C5;">
              <div style="font-weight:700;color:#FFFFFF;">Top Bowling Performer</div>
              <p style="font-size:0.86rem;margin-top:6px;">
                <b>{top_bowl['player_name']}</b> leads all bowlers at <b>{top_bowl['reliability_score']:.1f}/100</b>,
                delivering a Pressure Economy of <b>{fmt_num(top_bowl['pressure_econ'], 2)} rpo</b> and
                <b>{int(top_bowl['pressure_wickets'])} pressure wickets</b> across {int(top_bowl['pressure_balls'])} legal balls.
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
with ins_cols[2]:
    unavail_names = bowlers[bowlers["reliability_score"].isna()]["player_name"].tolist() + batters[batters["reliability_score"].isna()]["player_name"].tolist()
    unavail_str = ", ".join(unavail_names) if unavail_names else "None"
    st.markdown(
        f"""
        <div class="insight-box" style="border-left-color:#F39C12;">
          <div style="font-weight:700;color:#FFFFFF;">Data Coverage & Integrity Note</div>
          <p style="font-size:0.86rem;margin-top:6px;">
            <b>{len(valid_bat) + len(valid_bowl)}/20</b> shortlisted players have empirical pressure records under active filters.
            Players lacking ball-by-ball records (<b>{unavail_str}</b>) are transparently marked <i>Insufficient Data</i> — never fabricated.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ── Shortlist Coverage Table ───────────────────────────────────────────────────
section_header("Fixed 20-Player Shortlist Coverage Overview", "Verified player_id mapping & dataset presence")

cov_disp = registry[
    [
        "player_name",
        "player_id",
        "role_group",
        "matches_in_p11_played",
        "striker_deliveries",
        "bowler_deliveries",
        "coverage_status",
    ]
].copy()
cov_disp.columns = [
    "Player",
    "Player ID",
    "Role Group",
    "Matches Played (P11)",
    "Balls Faced (BBB)",
    "Balls Bowled (BBB)",
    "Dataset Coverage Status",
]
st.dataframe(cov_disp, width="stretch", hide_index=True)
