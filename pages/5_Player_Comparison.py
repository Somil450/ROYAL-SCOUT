"""
pages/5_Player_Comparison.py
Universal 2-to-4 Player Comparison Engine for ALL 20 Shortlisted Players (10 Batters & 10 Bowlers):
  - Tab 1: Complete Real All-Format Career Comparison (Works for ALL 20 players — zero empty charts)
           + Side-by-Side Strong Points & Weak Points to Work On
  - Tab 2: Competition Pack Pressure, Phase & Matchup Comparison (2022–2026 Ball-by-Ball)
"""
import os
import sys
from typing import Any, Dict, List
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

st.set_page_config(page_title="Player Comparison | ROYAL SCOUT", page_icon="⚖️", layout="wide")

from analysis.external_career_stats import (
    EXTERNAL_BATTER_STATS,
    EXTERNAL_BOWLER_STATS,
    EXTERNAL_RETRIEVAL_DATE,
)
from analysis.ranking_model import explain_ranking_pair
from ui_components import (
    fmt_num,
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
bowlers = results["bowlers"]

render_top_bar("UNIVERSAL PLAYER COMPARISON", audit, active_filters)

c_role, c_pick = st.columns([1, 2.8])
with c_role:
    role = st.radio("Comparison Pool", ["Batters (All 10)", "Bowlers (All 10)"], horizontal=True)

is_batter = role.startswith("Batters")
pool = batters if is_batter else bowlers
ext_map = EXTERNAL_BATTER_STATS if is_batter else EXTERNAL_BOWLER_STATS
names = pool["player_name"].tolist()
default_picks = names[:3] if len(names) >= 3 else names[:2]

with c_pick:
    selected = st.multiselect(
        f"Select 2 to 4 {'Batters' if is_batter else 'Bowlers'} to Compare (All 10 Supported)",
        options=names,
        default=default_picks,
        max_selections=4,
    )

if len(selected) < 2:
    st.info("Select at least 2 players above to compare their real all-format careers, pressure profiles, matchups, and strong/weak points.")
    st.stop()

sub = pool[pool["player_name"].isin(selected)].copy()
sub["_ord"] = sub["player_name"].apply(lambda x: selected.index(x))
sub = sub.sort_values("_ord").drop(columns=["_ord"]).reset_index(drop=True)

palette = ["#EA1A85", "#3B82F6", "#10B981", "#F5C542"]


def _norm(val: Any, lo: float, hi: float, invert: bool = False) -> float:
    if val is None or pd.isna(val):
        return 0.0
    v = float(val)
    if hi == lo:
        return 50.0
    pct = (v - lo) / (hi - lo) * 100.0
    if invert:
        pct = 100.0 - pct
    return round(max(0.0, min(100.0, pct)), 1)


# ── Header Player Summary Cards ────────────────────────────────────────────────
cols = st.columns(len(sub))
for idx, (_, row) in enumerate(sub.iterrows()):
    pname = row["player_name"]
    ext = ext_map.get(pname, {})
    with cols[idx]:
        avatar = player_avatar_html(pname, size=68, ring_color=palette[idx])
        badge = status_badge_html(row["reliability_status"])
        rk = f"#{int(row['rank'])}" if pd.notna(row["rank"]) else "Unranked (0 BBB)"
        sc_txt = f"{row['reliability_score']:.1f}/100" if pd.notna(row["reliability_score"]) else "Career-Only"
        if is_batter:
            career_quick = f"T20: {ext.get('ext_runs', 0):,}r @ SR {fmt_num(ext.get('ext_sr'), 1)}"
        else:
            career_quick = f"T20: {ext.get('ext_wickets', 0)}w @ Econ {fmt_num(ext.get('ext_econ'), 2)}"
        st.markdown(
            f"""
            <div class="player-card" style="border-top:3.5px solid {palette[idx]};text-align:center;padding:16px 14px;">
              {avatar}
              <h4 style="margin:10px 0 4px 0;font-size:1.04rem;">{pname}</h4>
              <div style="margin-bottom:6px;">{badge}</div>
              <div style="font-family:Rajdhani,sans-serif;font-size:1.45rem;font-weight:700;color:{palette[idx]};line-height:1.1;">{sc_txt}</div>
              <div style="font-size:0.75rem;color:#94A3B8;margin-top:3px;">Dataset Rank: {rk}</div>
              <div style="font-size:0.77rem;color:#E2E8F0;margin-top:5px;padding-top:6px;border-top:1px solid rgba(255,255,255,0.08);">
                <b>{ext.get('total_senior_matches', 0)} Senior Matches</b><br/>{career_quick}
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

tab_career, tab_pressure = st.tabs([
    "1. Complete All-Format Real Career & Strong/Weak Points (All 20 Players)",
    "2. Competition Pack Pressure & Matchup Comparison (2022–2026 BBB)",
])

# ==============================================================================
# TAB 1: COMPLETE REAL ALL-FORMAT CAREER COMPARISON (WORKS FOR ALL 20 PLAYERS)
# ==============================================================================
with tab_career:
    st.caption(
        f"Real verified career records across ALL formats & leagues (Overall T20, IPL, T20I, List A/ODI & First-Class — "
        f"verified {EXTERNAL_RETRIEVAL_DATE} from ESPNcricinfo / CricTracker / ICC / Wikipedia). Works for every single player on the 20-man shortlist."
    )

    c_rad, c_bar = st.columns(2)

    with c_rad:
        fig_cr = go.Figure()
        if is_batter:
            axes = ["T20 Strike Rate", "T20 Average", "T20 Run Volume", "All-Format Volume", "List A Avg", "First-Class Avg"]
            theta = axes + [axes[0]]
            for idx, (_, row) in enumerate(sub.iterrows()):
                ext = ext_map.get(row["player_name"], {})
                vals = [
                    _norm(ext.get("ext_sr"), 105.0, 160.0),
                    _norm(ext.get("ext_avg"), 12.0, 40.0),
                    _norm(ext.get("ext_runs"), 0.0, 5000.0),
                    _norm(ext.get("total_senior_matches"), 0.0, 350.0),
                    _norm(ext.get("la_avg"), 15.0, 60.0),
                    _norm(ext.get("fc_avg"), 15.0, 55.0),
                ]
                vals.append(vals[0])
                fig_cr.add_trace(
                    go.Scatterpolar(
                        r=vals,
                        theta=theta,
                        fill="toself",
                        name=row["player_name"],
                        line=dict(color=palette[idx], width=2.4),
                        opacity=0.68,
                    )
                )
            rad_title = "All-Format Batter Career Profile Radar (0–100 Benchmark)"
        else:
            axes = ["T20 Economy (Best)", "T20 Avg (Best)", "T20 Wickets", "All-Format Volume", "List A Wickets", "First-Class Wickets"]
            theta = axes + [axes[0]]
            for idx, (_, row) in enumerate(sub.iterrows()):
                ext = ext_map.get(row["player_name"], {})
                vals = [
                    _norm(ext.get("ext_econ"), 6.5, 10.5, invert=True) if ext.get("ext_econ") is not None else 0.0,
                    _norm(ext.get("ext_avg"), 15.0, 38.0, invert=True) if ext.get("ext_avg") is not None else 0.0,
                    _norm(ext.get("ext_wickets"), 0.0, 250.0),
                    _norm(ext.get("total_senior_matches"), 0.0, 300.0),
                    _norm(ext.get("la_wickets"), 0.0, 115.0),
                    _norm(ext.get("fc_wickets"), 0.0, 175.0),
                ]
                vals.append(vals[0])
                fig_cr.add_trace(
                    go.Scatterpolar(
                        r=vals,
                        theta=theta,
                        fill="toself",
                        name=row["player_name"],
                        line=dict(color=palette[idx], width=2.4),
                        opacity=0.68,
                    )
                )
            rad_title = "All-Format Bowler Career Profile Radar (0–100 Benchmark)"

        fig_cr.update_layout(
            polar=dict(
                bgcolor="#0E152B",
                radialaxis=dict(visible=True, range=[0, 100], gridcolor="rgba(255,255,255,0.09)", tickfont=dict(color="#94A3B8", size=9.5)),
                angularaxis=dict(gridcolor="rgba(255,255,255,0.09)", tickfont=dict(color="#F8FAFC", size=10.5)),
            )
        )
        style_plotly(fig_cr, rad_title, height=410)
        st.plotly_chart(fig_cr, width="stretch")

    with c_bar:
        fig_cb = go.Figure()
        if is_batter:
            cats = ["Overall T20 Avg", "List A / ODI Avg", "First-Class Avg"]
            for idx, (_, row) in enumerate(sub.iterrows()):
                ext = ext_map.get(row["player_name"], {})
                fig_cb.add_trace(
                    go.Bar(
                        name=row["player_name"],
                        x=cats,
                        y=[ext.get("ext_avg") or 0, ext.get("la_avg") or 0, ext.get("fc_avg") or 0],
                        marker_color=palette[idx],
                        text=[fmt_num(ext.get("ext_avg"), 1), fmt_num(ext.get("la_avg"), 1), fmt_num(ext.get("fc_avg"), 1)],
                        textposition="outside",
                        textfont=dict(color="#F8FAFC", size=10.5),
                    )
                )
            fig_cb.update_layout(barmode="group")
            style_plotly(fig_cb, "Multi-Format Batting Average Comparison", "Format", "Batting Average", height=410)
        else:
            cats = ["Overall T20 Wkts", "List A / ODI Wkts", "First-Class Wkts"]
            for idx, (_, row) in enumerate(sub.iterrows()):
                ext = ext_map.get(row["player_name"], {})
                fig_cb.add_trace(
                    go.Bar(
                        name=row["player_name"],
                        x=cats,
                        y=[ext.get("ext_wickets") or 0, ext.get("la_wickets") or 0, ext.get("fc_wickets") or 0],
                        marker_color=palette[idx],
                        text=[str(ext.get("ext_wickets") or 0), str(ext.get("la_wickets") or 0), str(ext.get("fc_wickets") or 0)],
                        textposition="outside",
                        textfont=dict(color="#F8FAFC", size=10.5),
                    )
                )
            fig_cb.update_layout(barmode="group")
            style_plotly(fig_cb, "Multi-Format Career Wickets Comparison", "Format", "Career Wickets", height=410)
        st.plotly_chart(fig_cb, width="stretch")

    # Side-by-Side All-Format Real Career Table
    section_header("Side-by-Side Real Career Matrix (All Formats & Leagues)", "Zero fabricated figures — exact verified career records")
    if is_batter:
        career_rows = [
            ("Total Senior Matches", lambda e: str(e.get("total_senior_matches", "—"))),
            ("Overall T20 Matches", lambda e: str(e.get("ext_matches", "—"))),
            ("Overall T20 Runs", lambda e: f"{e.get('ext_runs', 0):,}" if e.get("ext_runs") is not None else "—"),
            ("Overall T20 Avg / SR", lambda e: f"{fmt_num(e.get('ext_avg'), 2)} / {fmt_num(e.get('ext_sr'), 2)}"),
            ("Overall T20 HS (50s/100s)", lambda e: f"{e.get('ext_hs', '—')} ({e.get('ext_50s_100s', '—')})"),
            ("IPL Career", lambda e: str(e.get("ipl_summary", "—"))),
            ("T20I Career", lambda e: str(e.get("t20i_summary", "—"))),
            ("List A / ODI Career", lambda e: str(e.get("list_a_summary", "—"))),
            ("First-Class Career", lambda e: str(e.get("fc_summary", "—"))),
            ("Tactical Role Fit", lambda e: str(e.get("tactical_role", "—"))),
            ("Verified Source", lambda e: str(e.get("source", "—"))),
        ]
    else:
        career_rows = [
            ("Total Senior Matches", lambda e: str(e.get("total_senior_matches", "—"))),
            ("Overall T20 Matches", lambda e: str(e.get("ext_matches", "—"))),
            ("Overall T20 Wickets", lambda e: str(e.get("ext_wickets", "—"))),
            ("Overall T20 Avg / Econ", lambda e: f"{fmt_num(e.get('ext_avg'), 2)} / {fmt_num(e.get('ext_econ'), 2)}"),
            ("Overall T20 BBI", lambda e: str(e.get("ext_bbi", "—"))),
            ("IPL Career", lambda e: str(e.get("ipl_summary", "—"))),
            ("T20I Career", lambda e: str(e.get("t20i_summary", "—"))),
            ("List A / ODI Career", lambda e: str(e.get("list_a_summary", "—"))),
            ("First-Class Career", lambda e: str(e.get("fc_summary", "—"))),
            ("Tactical Role Fit", lambda e: str(e.get("tactical_role", "—"))),
            ("Verified Source", lambda e: str(e.get("source", "—"))),
        ]

    mat_rows = []
    for lbl, fn in career_rows:
        rd = {"Career Dimension": lbl}
        for _, r in sub.iterrows():
            rd[r["player_name"]] = fn(ext_map.get(r["player_name"], {}))
        mat_rows.append(rd)
    st.dataframe(pd.DataFrame(mat_rows), width="stretch", hide_index=True)

    # Side-by-Side Strong Points & Weak Points to Work On
    section_header("Side-by-Side Strong Points & Weak Points to Work On", "Derived directly from real career + ball-by-ball matchup evidence")
    for idx, (_, row) in enumerate(sub.iterrows()):
        pname = row["player_name"]
        ext = ext_map.get(pname, {})
        sw_html = render_strengths_weaknesses_html(
            ext.get("strong_points", []),
            ext.get("weak_points_to_work", []),
            title_strong=f"{pname} — Strong Points (Real Data)",
            title_weak=f"{pname} — Weak Points to Work On",
        )
        st.markdown(
            f"""
            <div class="player-card" style="border-left:4px solid {palette[idx]};padding:14px 18px;">
              <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
                <span style="font-family:Montserrat,sans-serif;font-weight:800;font-size:1.0rem;color:#F8FAFC;">{pname}</span>
                <span class="role-chip">{ext.get('tactical_role', row['role_suitability'])}</span>
              </div>
              {sw_html}
            </div>
            """,
            unsafe_allow_html=True,
        )


# ==============================================================================
# TAB 2: COMPETITION PACK PRESSURE & MATCHUP COMPARISON (2022–2026 BALL-BY-BALL)
# ==============================================================================
with tab_pressure:
    st.caption("Computed strictly from the supplied 2022–2026 IPL & T20I ball-by-ball CSV dataset (200,999 deliveries).")

    no_bbb = sub[sub["has_data"] != True]["player_name"].tolist()  # noqa: E712
    if no_bbb:
        st.info(
            f"**Dataset Coverage Notice:** {', '.join(no_bbb)} have 0 ball-by-ball deliveries in the 2022–2026 competition CSV pack "
            f"(squad/bench entries only). Their complete verified multi-format careers & strong/weak points are compared in **Tab 1**."
        )

    if is_batter:
        comp_keys = [
            ("pressure_sr", "Pressure SR"),
            ("pressure_avg", "Pressure Avg"),
            ("pressure_dot_control", "Dot-Ball Control"),
            ("pressure_boundary", "Boundary Prod"),
            ("consistency", "Consistency"),
            ("sample_size", "Sample Reliability"),
        ]
    else:
        comp_keys = [
            ("pressure_economy", "Pressure Economy"),
            ("pressure_wickets", "Pressure Wickets"),
            ("pressure_dot_pct", "Pressure Dot%"),
            ("boundary_prevention", "Boundary Prev"),
            ("consistency", "Consistency"),
            ("sample_size", "Sample Reliability"),
        ]

    r_col, b_col = st.columns(2)

    with r_col:
        fig_radar = go.Figure()
        theta_labels = [lbl for _, lbl in comp_keys] + [comp_keys[0][1]]
        has_any_radar = False
        for idx, (_, row) in enumerate(sub.iterrows()):
            comps = row.get("score_components") or {}
            if not comps:
                continue
            has_any_radar = True
            vals = [float(comps.get(k, 0) or 0) for k, _ in comp_keys]
            vals.append(vals[0])
            fig_radar.add_trace(
                go.Scatterpolar(
                    r=vals,
                    theta=theta_labels,
                    fill="toself",
                    name=row["player_name"],
                    line=dict(color=palette[idx], width=2.4),
                    opacity=0.68,
                )
            )
        if has_any_radar:
            fig_radar.update_layout(
                polar=dict(
                    bgcolor="#0E152B",
                    radialaxis=dict(visible=True, range=[0, 100], gridcolor="rgba(255,255,255,0.09)", tickfont=dict(color="#94A3B8", size=9.5)),
                    angularaxis=dict(gridcolor="rgba(255,255,255,0.09)", tickfont=dict(color="#F8FAFC", size=10.5)),
                )
            )
            style_plotly(fig_radar, "Pressure Reliability Component Radar (0–100)", height=410)
            st.plotly_chart(fig_radar, width="stretch")
        else:
            st.warning("None of the currently selected players have ball-by-ball deliveries in the active dataset filter. View Tab 1 for their verified career comparison.")

    with b_col:
        fig_match = go.Figure()
        has_match_data = False
        if is_batter:
            for idx, (_, row) in enumerate(sub.iterrows()):
                if not row.get("has_data"):
                    continue
                has_match_data = True
                fig_match.add_trace(
                    go.Bar(
                        name=row["player_name"],
                        x=["vs Pace SR", "vs Spin SR", "Powerplay SR", "Middle SR", "Death SR"],
                        y=[row.get("pace_sr"), row.get("spin_sr"), row.get("powerplay_sr"), row.get("middle_sr"), row.get("death_sr")],
                        marker_color=palette[idx],
                    )
                )
            m_title = "Pace vs Spin & Phase Strike Rate (2022–2026 BBB)"
            m_y = "Strike Rate (runs / 100 balls)"
        else:
            for idx, (_, row) in enumerate(sub.iterrows()):
                if not row.get("has_data"):
                    continue
                has_match_data = True
                fig_match.add_trace(
                    go.Bar(
                        name=row["player_name"],
                        x=["vs RHB Econ", "vs LHB Econ", "Powerplay Econ", "Middle Econ", "Death Econ"],
                        y=[row.get("vs_rhb_econ"), row.get("vs_lhb_econ"), row.get("powerplay_econ"), row.get("middle_econ"), row.get("death_econ")],
                        marker_color=palette[idx],
                    )
                )
            m_title = "vs RHB/LHB & Phase Economy Rate (Lower = Better)"
            m_y = "Economy Rate (runs / over)"

        if has_match_data:
            fig_match.update_layout(barmode="group")
            style_plotly(fig_match, m_title, "Matchup / Phase", m_y, height=410)
            st.plotly_chart(fig_match, width="stretch")
        else:
            st.warning("No ball-by-ball matchup splits available for the selected players under active filters.")

    # Side-by-Side Ball-by-Ball Table
    section_header("Side-by-Side Dataset Telemetry (2022–2026 BBB)", "Exact ball-by-ball pressure & matchup metrics")
    if is_batter:
        spec = [
            ("Reliability Score (0–100)", "reliability_score", 1, ""),
            ("Sample Status", "reliability_status", None, ""),
            ("Dataset Matches / Inn", None, "mi_bat", ""),
            ("Dataset Runs (BF)", None, "rb_bat", ""),
            ("Overall Avg / SR", None, "avgsr_bat", ""),
            ("Pressure Sample", None, "pb_bat", ""),
            ("Pressure SR / Avg", None, "psra_bat", ""),
            ("Pressure vs Normal SR Δ", "pressure_vs_normal_sr_delta", 1, ""),
            ("Pressure Dot% / Bnd%", None, "pdb_bat", ""),
            ("vs Pace (SR / Avg / Balls)", None, "pace_bat", ""),
            ("vs Spin (SR / Avg / Balls)", None, "spin_bat", ""),
            ("Most Common Dismissal", "top_dismissal_mode", None, ""),
            ("Successful Chase SR", "successful_chase_sr", 1, ""),
        ]
    else:
        spec = [
            ("Reliability Score (0–100)", "reliability_score", 1, ""),
            ("Sample Status", "reliability_status", None, ""),
            ("Dataset Matches / Spells", None, "ms_bowl", ""),
            ("Overs / Wickets", None, "ow_bowl", ""),
            ("Overall Econ / Avg", None, "ea_bowl", ""),
            ("Pressure Sample", None, "pb_bowl", ""),
            ("Pressure Econ / Wkts", None, "pew_bowl", ""),
            ("Pressure Dot% / Bnd Prev%", None, "pdb_bowl", ""),
            ("vs RHB (Econ / Wkts / Balls)", None, "rhb_bowl", ""),
            ("vs LHB (Econ / Wkts / Balls)", None, "lhb_bowl", ""),
            ("Death Econ / Wkts", None, "death_bowl", ""),
            ("Defending Econ", "defending_econ", 2, ""),
        ]

    comp_rows = []
    for label, col_k, dec, suf in spec:
        row_dict = {"Metric (2022–2026 BBB)": label}
        for _, r in sub.iterrows():
            if not r.get("has_data") and dec not in (None,):
                row_dict[r["player_name"]] = "0 BBB deliveries"
            elif dec == "mi_bat":
                row_dict[r["player_name"]] = f"{int(r.get('matches', 0))} mat / {int(r.get('innings', 0))} inn"
            elif dec == "rb_bat":
                row_dict[r["player_name"]] = f"{int(r.get('runs', 0))} runs ({int(r.get('balls_faced', 0))}b)"
            elif dec == "avgsr_bat":
                row_dict[r["player_name"]] = f"{fmt_num(r.get('average'), 1)} / {fmt_num(r.get('strike_rate'), 1)}"
            elif dec == "pb_bat":
                row_dict[r["player_name"]] = f"{int(r.get('pressure_balls', 0))}b ({int(r.get('pressure_innings', 0))} inn)"
            elif dec == "psra_bat":
                row_dict[r["player_name"]] = f"{fmt_num(r.get('pressure_sr'), 1)} / {fmt_num(r.get('pressure_avg'), 1)}"
            elif dec == "pdb_bat":
                row_dict[r["player_name"]] = f"{fmt_num(r.get('pressure_dot_pct'), 1)}% / {fmt_num(r.get('pressure_boundary_pct'), 1)}%"
            elif dec == "pace_bat":
                row_dict[r["player_name"]] = f"{fmt_num(r.get('pace_sr'), 1)} / {fmt_num(r.get('pace_avg'), 1)} ({int(r.get('pace_balls', 0))}b)"
            elif dec == "spin_bat":
                row_dict[r["player_name"]] = f"{fmt_num(r.get('spin_sr'), 1)} / {fmt_num(r.get('spin_avg'), 1)} ({int(r.get('spin_balls', 0))}b)"
            elif dec == "ms_bowl":
                row_dict[r["player_name"]] = f"{int(r.get('matches', 0))} mat / {int(r.get('bowling_innings', 0))} spells"
            elif dec == "ow_bowl":
                row_dict[r["player_name"]] = f"{r.get('overs', '0.0')} ov / {int(r.get('wickets', 0))}w"
            elif dec == "ea_bowl":
                row_dict[r["player_name"]] = f"{fmt_num(r.get('economy'), 2)} / {fmt_num(r.get('bowling_avg'), 1)}"
            elif dec == "pb_bowl":
                row_dict[r["player_name"]] = f"{int(r.get('pressure_balls', 0))}b ({int(r.get('pressure_spells', 0))} spells)"
            elif dec == "pew_bowl":
                row_dict[r["player_name"]] = f"{fmt_num(r.get('pressure_econ'), 2)} / {int(r.get('pressure_wickets', 0))}w"
            elif dec == "pdb_bowl":
                row_dict[r["player_name"]] = f"{fmt_num(r.get('pressure_dot_pct'), 1)}% / {fmt_num(r.get('pressure_boundary_prevention'), 1)}%"
            elif dec == "rhb_bowl":
                row_dict[r["player_name"]] = f"{fmt_num(r.get('vs_rhb_econ'), 2)} / {int(r.get('vs_rhb_wickets', 0))}w ({int(r.get('vs_rhb_balls', 0))}b)"
            elif dec == "lhb_bowl":
                row_dict[r["player_name"]] = f"{fmt_num(r.get('vs_lhb_econ'), 2)} / {int(r.get('vs_lhb_wickets', 0))}w ({int(r.get('vs_lhb_balls', 0))}b)"
            elif dec == "death_bowl":
                row_dict[r["player_name"]] = f"{fmt_num(r.get('death_econ'), 2)} / {int(r.get('death_wickets', 0))}w"
            elif dec is None:
                v = r.get(col_k)
                row_dict[r["player_name"]] = str(v) if pd.notna(v) else "N/A"
            else:
                row_dict[r["player_name"]] = fmt_num(r.get(col_k), dec, suf)
        comp_rows.append(row_dict)

    st.dataframe(pd.DataFrame(comp_rows), width="stretch", hide_index=True)

    # Pairwise Evidence Verdicts
    section_header("Evidence-Based Scouting Verdict", "Pairwise comparison on empirical pressure reliability")
    ranked_sub = sub.sort_values(by="reliability_score", ascending=False, na_position="last").reset_index(drop=True)
    top_r = ranked_sub.iloc[0].to_dict()
    for i in range(1, len(ranked_sub)):
        other_r = ranked_sub.iloc[i].to_dict()
        expl = explain_ranking_pair(top_r, other_r, role="Batter" if is_batter else "Bowler")
        st.markdown(
            f"""
            <div class="insight-box" style="border-left-color:#EA1A85;">
              <div style="font-weight:700;color:#F8FAFC;">Verdict #{i}: {top_r['player_name']} vs. {other_r['player_name']}</div>
              <div style="font-size:0.86rem;color:#CBD5E1;margin-top:4px;line-height:1.5;">{expl}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
