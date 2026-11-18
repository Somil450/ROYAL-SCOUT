"""
pages/4_Pressure_Lab.py
Interactive Match-Context Pressure Lab — The Analytical Centerpiece of ROYAL SCOUT.
"""
import os
import sys
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

st.set_page_config(page_title="Pressure Lab | ROYAL SCOUT", page_icon="🔥", layout="wide")

from analysis.constants import COLORS
from ui_components import (
    metric_card,
    render_sidebar_and_filters,
    render_top_bar,
    section_header,
    style_plotly,
)

base, results, active_filters = render_sidebar_and_filters(show_weight_controls=False)
audit = base["audit"]
batters = results["batters"]
bowlers = results["bowlers"]
bbb_f = results["bbb_filtered"]
pres_sum = results["pressure_summary"]

render_top_bar("PRESSURE LAB", audit, active_filters)

# Local interactive Pressure Lab controls
f1, f2, f3 = st.columns([1.2, 1.4, 1.4])
with f1:
    role_view = st.radio("Analytical Focus", ["Both Roles", "Batters Only", "Bowlers Only"], horizontal=True)
with f2:
    pres_tier = st.multiselect(
        "Pressure Tier Focus (for Contextual Charts)",
        options=["Normal", "Moderate Pressure", "High Pressure"],
        default=["Normal", "Moderate Pressure", "High Pressure"],
    )
with f3:
    player_focus = st.multiselect(
        "Highlight Specific Shortlist Players",
        options=batters["player_name"].tolist() + bowlers["player_name"].tolist(),
        default=[],
        placeholder="All 20 shortlisted players",
    )

bbb_lab = bbb_f[bbb_f["pressure_category"].isin(pres_tier)] if pres_tier else bbb_f

# ── Pressure Tier KPI Strip ────────────────────────────────────────────────────
k1, k2, k3, k4 = st.columns(4)
hp_row = pres_sum[pres_sum["pressure_category"] == "High Pressure"]
mp_row = pres_sum[pres_sum["pressure_category"] == "Moderate Pressure"]
nm_row = pres_sum[pres_sum["pressure_category"] == "Normal"]

with k1:
    val = f"{hp_row['share_pct'].iloc[0]:.1f}%" if len(hp_row) else "0%"
    dlt = f"{int(hp_row['deliveries'].iloc[0]):,} deliveries" if len(hp_row) else ""
    metric_card("High Pressure Share", val, dlt, accent="pink")
with k2:
    val = f"{mp_row['share_pct'].iloc[0]:.1f}%" if len(mp_row) else "0%"
    dlt = f"{int(mp_row['deliveries'].iloc[0]):,} deliveries" if len(mp_row) else ""
    metric_card("Moderate Pressure Share", val, dlt, accent="blue")
with k3:
    hp_bpw = f"{hp_row['balls_per_wicket'].iloc[0]:.1f}" if len(hp_row) and pd.notna(hp_row["balls_per_wicket"].iloc[0]) else "N/A"
    nm_bpw = f"{nm_row['balls_per_wicket'].iloc[0]:.1f}" if len(nm_row) and pd.notna(nm_row["balls_per_wicket"].iloc[0]) else "N/A"
    metric_card("High Pressure Balls/Wkt", hp_bpw, f"vs {nm_bpw} in Normal", accent="pink")
with k4:
    hp_rr = f"{hp_row['run_rate'].iloc[0]:.2f}" if len(hp_row) and pd.notna(hp_row["run_rate"].iloc[0]) else "N/A"
    metric_card("High Pressure Run Rate", hp_rr, "Runs per over (all matches)", accent="blue")

# ── Pressure vs Normal Scatter Plots ───────────────────────────────────────────
section_header("Pressure vs. Normal Performance Quadrants", "Bubble size = Pressure ball sample · Color = Reliability Index")

if role_view in ("Both Roles", "Batters Only"):
    vb = batters.dropna(subset=["normal_sr", "pressure_sr", "reliability_score"]).copy()
    if player_focus:
        vb = vb[vb["player_name"].isin(player_focus)]
    if len(vb):
        fig_bs = px.scatter(
            vb,
            x="normal_sr",
            y="pressure_sr",
            size="pressure_balls",
            color="reliability_score",
            text="player_name",
            color_continuous_scale=[[0.0, "#4265C5"], [0.5, "#9B6DD7"], [1.0, "#F27AA8"]],
            size_max=34,
            hover_data={
                "pressure_balls": True,
                "pressure_innings": True,
                "pressure_avg": True,
                "pressure_dot_pct": True,
                "reliability_status": True,
            },
        )
        min_v = min(float(vb["normal_sr"].min()), float(vb["pressure_sr"].min())) - 12
        max_v = max(float(vb["normal_sr"].max()), float(vb["pressure_sr"].max())) + 12
        fig_bs.add_shape(type="line", x0=min_v, y0=min_v, x1=max_v, y1=max_v, line=dict(color="#AEBBD5", dash="dot", width=1.5))
        fig_bs.update_traces(textposition="top center", textfont=dict(color="#FFFFFF", size=11))
        style_plotly(
            fig_bs,
            "Batter Pressure Quadrant: Normal SR vs. Pressure SR (Above Diagonal = Elevates Under Pressure)",
            "Normal Situation Strike Rate (runs / 100 balls)",
            "Pressure Situation Strike Rate (runs / 100 balls)",
            height=430,
        )
        st.plotly_chart(fig_bs, width="stretch")
        st.caption("Points above the dotted y = x diagonal accelerate under pressure compared to normal match situations.")

if role_view in ("Both Roles", "Bowlers Only"):
    vw = bowlers.dropna(subset=["normal_econ", "pressure_econ", "reliability_score"]).copy()
    if player_focus:
        vw = vw[vw["player_name"].isin(player_focus)]
    if len(vw):
        fig_ws = px.scatter(
            vw,
            x="normal_econ",
            y="pressure_econ",
            size="pressure_balls",
            color="reliability_score",
            text="player_name",
            color_continuous_scale=[[0.0, "#E74C3C"], [0.5, "#4265C5"], [1.0, "#27AE60"]],
            size_max=34,
            hover_data={
                "pressure_balls": True,
                "pressure_spells": True,
                "pressure_wickets": True,
                "pressure_dot_pct": True,
                "reliability_status": True,
            },
        )
        min_e = min(float(vw["normal_econ"].min()), float(vw["pressure_econ"].min())) - 1.0
        max_e = max(float(vw["normal_econ"].max()), float(vw["pressure_econ"].max())) + 1.0
        fig_ws.add_shape(type="line", x0=min_e, y0=min_e, x1=max_e, y1=max_e, line=dict(color="#AEBBD5", dash="dot", width=1.5))
        fig_ws.update_traces(textposition="top center", textfont=dict(color="#FFFFFF", size=11))
        style_plotly(
            fig_ws,
            "Bowler Pressure Quadrant: Normal Economy vs. Pressure Economy (Below Diagonal = Tighter Under Pressure)",
            "Normal Situation Economy (runs / over)",
            "Pressure Situation Economy (runs / over)",
            height=430,
        )
        st.plotly_chart(fig_ws, width="stretch")
        st.caption("Points below the dotted y = x line concede fewer runs per over under pressure than in normal play.")

# ── Pressure Heatmaps: Innings Stage × Pressure Tier & Shortlist Matrix ────────
section_header("Pressure Heatmaps & Match-Context Diagnostics", "Required Run Rate, Wickets Remaining & Stage Interactions")

h1, h2 = st.columns(2)

with h1:
    # Heatmap 1: Shortlist Batters SR across Normal / Moderate / High Pressure
    bat_hm_rows = []
    short_bat_ids = batters[batters["has_data"] == True][["player_id", "player_name"]].values.tolist()  # noqa: E712
    for pid, pname in short_bat_ids:
        sub_p = bbb_f[bbb_f["striker_id"] == int(pid)]
        row_d = {"Player": pname}
        for cat in ["Normal", "Moderate Pressure", "High Pressure"]:
            sc = sub_p[sub_p["pressure_category"] == cat]
            bf = int(sc["is_batter_ball"].sum())
            row_d[cat] = round(sc["runs"].sum() / bf * 100.0, 1) if bf >= 5 else np.nan
        bat_hm_rows.append(row_d)
    hm_bat_df = pd.DataFrame(bat_hm_rows).set_index("Player")
    if len(hm_bat_df):
        fig_hm1 = go.Figure(
            data=go.Heatmap(
                z=hm_bat_df.values,
                x=hm_bat_df.columns.tolist(),
                y=hm_bat_df.index.tolist(),
                colorscale=[[0.0, "#101A36"], [0.45, "#4265C5"], [1.0, "#F27AA8"]],
                text=np.where(np.isnan(hm_bat_df.values), "—", np.round(hm_bat_df.values, 1).astype(str)),
                texttemplate="%{text}",
                textfont=dict(color="#FFFFFF", size=11),
                colorbar=dict(title="SR"),
                hovertemplate="<b>%{y}</b><br>%{x}<br>SR: %{z:.1f}<extra></extra>",
            )
        )
        style_plotly(fig_hm1, "Batter Strike Rate Heatmap Across Pressure Tiers (min 5 balls)", "Pressure Category", "", height=390)
        st.plotly_chart(fig_hm1, width="stretch")
        st.caption("Cells marked '—' indicate fewer than 5 deliveries in that specific tier.")

with h2:
    # Heatmap 2: Chase Wickets Remaining vs RRR Buckets (Dataset-wide Scoring & Wicket Stress)
    chase_df = bbb_lab[(bbb_lab["innings"] == 2) & (bbb_lab["required_run_rate"].notna())].copy()
    if len(chase_df):
        chase_df["rrr_bucket"] = pd.cut(
            chase_df["required_run_rate"],
            bins=[-0.1, 6, 8, 10, 12, 15, 100],
            labels=["<6", "6–8", "8–10", "10–12", "12–15", "15+"],
        )
        chase_df["wkt_bucket"] = pd.cut(
            chase_df["wickets_remaining"],
            bins=[-1, 3, 5, 7, 10],
            labels=["1–3 wkts", "4–5 wkts", "6–7 wkts", "8–10 wkts"],
        )
        piv = (
            chase_df.groupby(["wkt_bucket", "rrr_bucket"], observed=False)
            .apply(lambda g: (g["is_wicket"].sum() / max(1, g["is_legal_delivery"].sum())) * 100.0, include_groups=False)
            .unstack()
        )
        fig_hm2 = go.Figure(
            data=go.Heatmap(
                z=piv.values,
                x=[str(c) for c in piv.columns],
                y=[str(r) for r in piv.index],
                colorscale=[[0.0, "#131E3B"], [0.5, "#4265C5"], [1.0, "#F27AA8"]],
                text=np.round(piv.values, 1),
                texttemplate="%{text}%",
                textfont=dict(color="#FFFFFF", size=11),
                colorbar=dict(title="Wkt %"),
                hovertemplate="Wickets in Hand: %{y}<br>RRR: %{x}<br>Wicket Probability/Ball: %{z:.2f}%<extra></extra>",
            )
        )
        style_plotly(fig_hm2, "Chase Pressure Matrix: Wicket Rate (%) by RRR × Wickets Remaining", "Required Run Rate (rpo)", "Wickets Remaining", height=390)
        st.plotly_chart(fig_hm2, width="stretch")
        st.caption("Empirical validation of the pressure engine: wicket probability surges sharply as RRR climbs above 10 and wickets fall below 5.")

# ── RRR Analysis, Wickets Remaining & Death-Over Diagnostics ──────────────────
section_header("RRR, Wickets-Remaining & Stage Diagnostics", "How scoring rate and dismissal risk evolve across match context")

a1, a2 = st.columns(2)
with a1:
    chase_only = bbb_lab[(bbb_lab["innings"] == 2) & (bbb_lab["required_run_rate"].notna())].copy()
    if len(chase_only):
        chase_only["rrr_bin"] = pd.cut(
            chase_only["required_run_rate"],
            bins=[-0.1, 6, 8, 10, 12, 15, 100],
            labels=["<6 rpo", "6–8 rpo", "8–10 rpo", "10–12 rpo", "12–15 rpo", "15+ rpo"],
        )
        rrr_agg = (
            chase_only.groupby("rrr_bin", observed=False)
            .agg(runs=("total_runs", "sum"), legal=("is_legal_delivery", "sum"), wkts=("is_wicket", "sum"))
            .reset_index()
        )
        rrr_agg["actual_rr"] = np.where(rrr_agg["legal"] > 0, rrr_agg["runs"] / rrr_agg["legal"] * 6.0, np.nan)
        rrr_agg["wkt_pct"] = np.where(rrr_agg["legal"] > 0, rrr_agg["wkts"] / rrr_agg["legal"] * 100.0, np.nan)

        fig_rrr = go.Figure()
        fig_rrr.add_trace(go.Bar(name="Actual Run Rate (rpo)", x=rrr_agg["rrr_bin"].astype(str), y=rrr_agg["actual_rr"], marker_color=COLORS["royal_blue"]))
        fig_rrr.add_trace(go.Scatter(name="Wicket Rate (%/ball)", x=rrr_agg["rrr_bin"].astype(str), y=rrr_agg["wkt_pct"], yaxis="y2", mode="lines+markers", line=dict(color=COLORS["pink"], width=3)))
        style_plotly(fig_rrr, "Chasing Response Curve by Required Run Rate", "Required Run Rate Bucket", "Actual Run Rate (rpo)", height=380)
        fig_rrr.update_layout(
            yaxis2=dict(title="Wicket Rate (%/ball)", overlaying="y", side="right", color="#F27AA8", showgrid=False)
        )
        st.plotly_chart(fig_rrr, width="stretch")
        st.caption("Notice how actual run rate plateaus above 12 RRR while wicket risk spikes — proving why high-RRR chases are severe pressure.")

with a2:
    # Over-by-over pressure intensity & run rate trend across overs 1-20
    ov_agg = (
        bbb_lab[bbb_lab["innings"].isin([1, 2])]
        .groupby("overid")
        .agg(
            runs=("total_runs", "sum"),
            legal=("is_legal_delivery", "sum"),
            avg_pressure=("pressure_score", "mean"),
            high_share=("pressure_category", lambda s: (s == "High Pressure").mean() * 100.0),
        )
        .reset_index()
    )
    if len(ov_agg):
        ov_agg["rr"] = np.where(ov_agg["legal"] > 0, ov_agg["runs"] / ov_agg["legal"] * 6.0, np.nan)
        fig_ov = go.Figure()
        fig_ov.add_trace(go.Bar(name="High-Pressure Share (%)", x=ov_agg["overid"], y=ov_agg["high_share"], marker_color="rgba(242,122,168,0.45)"))
        fig_ov.add_trace(go.Scatter(name="Average Run Rate (rpo)", x=ov_agg["overid"], y=ov_agg["rr"], yaxis="y2", mode="lines+markers", line=dict(color="#4265C5", width=3)))
        style_plotly(fig_ov, "Over-by-Over High-Pressure Incidence & Scoring Rate (Overs 1–20)", "Over Number", "High-Pressure Deliveries (%)", height=380)
        fig_ov.update_layout(
            yaxis2=dict(title="Run Rate (rpo)", overlaying="y", side="right", color="#7D98E0", showgrid=False)
        )
        st.plotly_chart(fig_ov, width="stretch")
        st.caption("Even in overs 16–20, not 100% of deliveries are High Pressure — one-sided chases like 5 off 30 remain Normal.")

# ── High-Pressure Specific Rankings Table ──────────────────────────────────────
section_header("Pure High-Pressure Sub-Table", "Strictly High Pressure deliveries only (excluding Moderate & Normal)")

hp1, hp2 = st.columns(2)
with hp1:
    st.markdown("##### Batters in High Pressure Only")
    hb = batters[batters["high_pressure_balls"] > 0][
        ["player_name", "high_pressure_innings", "high_pressure_balls", "high_pressure_runs", "high_pressure_sr", "high_pressure_avg", "high_pressure_dot_pct"]
    ].sort_values("high_pressure_sr", ascending=False)
    hb.columns = ["Batter", "HP Inn", "HP Balls", "HP Runs", "HP SR", "HP Avg", "HP Dot%"]
    st.dataframe(hb, width="stretch", hide_index=True)

with hp2:
    st.markdown("##### Bowlers in High Pressure Only")
    hw = bowlers[bowlers["high_pressure_balls"] > 0][
        ["player_name", "high_pressure_spells", "high_pressure_balls", "high_pressure_wickets", "high_pressure_econ", "high_pressure_dot_pct"]
    ].sort_values("high_pressure_econ", ascending=True)
    hw.columns = ["Bowler", "HP Spells", "HP Balls", "HP Wkts", "HP Econ", "HP Dot%"]
    st.dataframe(hw, width="stretch", hide_index=True)
