"""
pages/5_Player_Comparison.py
Unlimited Multi-Player Comparison Engine — Compare 2 up to ALL 10 Batters,
ALL 10 Bowlers, OR ALL 20 Players simultaneously:
  - Tab 1: Complete All-Format Real Career Comparison & Strong/Weak Points (Works for ALL 20 Players)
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
batters = results["batters"].copy()
bowlers = results["bowlers"].copy()
batters["role_pool"] = "Batter"
bowlers["role_pool"] = "Bowler"

render_top_bar("UNIVERSAL ALL-PLAYER COMPARISON", audit, active_filters)

# 20-color distinct broadcast palette (supports all 20 players simultaneously!)
PALETTE = [
    "#EA1A85", "#3B82F6", "#10B981", "#F5C542", "#A855F7",
    "#06B6D4", "#F97316", "#EC4899", "#22C55E", "#6366F1",
    "#EAB308", "#14B8A6", "#F43F5E", "#60A5FA", "#84CC16",
    "#C084FC", "#FB923C", "#2DD4BF", "#F472B6", "#38BDF8",
]

# ── Pool Selector & Unlimited Multi-Player Controls ───────────────────────────
c_role, c_btns = st.columns([2.2, 1.8])
with c_role:
    role = st.radio(
        "Comparison Pool",
        ["Batters (All 10)", "Bowlers (All 10)", "All 20 Players (Cross-Role)"],
        horizontal=True,
        key="cmp_pool_radio",
    )

is_batter = role.startswith("Batters")
is_bowler = role.startswith("Bowlers")
is_all20 = role.startswith("All 20")

if is_batter:
    pool = batters.copy()
    ext_map = EXTERNAL_BATTER_STATS
elif is_bowler:
    pool = bowlers.copy()
    ext_map = EXTERNAL_BOWLER_STATS
else:
    pool = pd.concat([batters, bowlers], ignore_index=True)
    pool = pool.sort_values(by="reliability_score", ascending=False, na_position="last").reset_index(drop=True)
    ext_map = {**EXTERNAL_BATTER_STATS, **EXTERNAL_BOWLER_STATS}

names = pool["player_name"].tolist()
ms_key = f"cmp_sel_{role}"
if ms_key not in st.session_state:
    st.session_state[ms_key] = list(names)  # Default: compare ALL players in pool at once!

with c_btns:
    st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)
    b1, b2, b3 = st.columns(3)
    with b1:
        if st.button(f"Select All ({len(names)})", width="stretch", key=f"btn_all_{role}"):
            st.session_state[ms_key] = list(names)
            st.rerun()
    with b2:
        if st.button("Top 5", width="stretch", key=f"btn_top5_{role}"):
            st.session_state[ms_key] = names[:5]
            st.rerun()
    with b3:
        if st.button("Top 3", width="stretch", key=f"btn_top3_{role}"):
            st.session_state[ms_key] = names[:3]
            st.rerun()

selected = st.multiselect(
    f"Select Players to Compare — Unlimited (2 up to ALL {len(names)} at once)",
    options=names,
    key=ms_key,
)

if len(selected) < 2:
    st.info(f"Select at least 2 players (or click **Select All ({len(names)})**) to activate full comparison charts and tables.")
    st.stop()

sub = pool[pool["player_name"].isin(selected)].copy()
sub["_ord"] = sub["player_name"].apply(lambda x: selected.index(x))
sub = sub.sort_values("_ord").drop(columns=["_ord"]).reset_index(drop=True)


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


def _color(idx: int) -> str:
    return PALETTE[idx % len(PALETTE)]


# ── Responsive Multi-Player Card Grid (Never Squishes — Works for 2 to 20 Players!) ──
cards_html = []
for idx, (_, row) in enumerate(sub.iterrows()):
    pname = row["player_name"]
    r_pool = row["role_pool"]
    ext = ext_map.get(pname, {})
    col_hex = _color(idx)
    avatar = player_avatar_html(pname, size=56, ring_color=col_hex)
    badge = status_badge_html(row["reliability_status"])
    rk = f"#{int(row['rank'])}" if pd.notna(row["rank"]) else "Unranked"
    sc_txt = f"{row['reliability_score']:.1f}/100" if pd.notna(row["reliability_score"]) else "Career-Only"
    if r_pool == "Batter":
        career_quick = f"T20: {ext.get('ext_runs', 0):,}r @ SR {fmt_num(ext.get('ext_sr'), 1)}"
    else:
        career_quick = f"T20: {ext.get('ext_wickets', 0)}w @ Econ {fmt_num(ext.get('ext_econ'), 2)}"
    role_tag = f" · {r_pool}" if is_all20 else ""
    cards_html.append(
        f"""
        <div class="compare-mini-card" style="border-top:3.5px solid {col_hex};">
          {avatar}
          <div style="font-family:Montserrat,sans-serif;font-weight:800;font-size:0.94rem;color:#F8FAFC;margin:8px 0 4px 0;">{pname}</div>
          <div style="margin-bottom:5px;">{badge}</div>
          <div style="font-family:Rajdhani,sans-serif;font-size:1.35rem;font-weight:700;color:{col_hex};line-height:1.05;">{sc_txt}</div>
          <div style="font-size:0.72rem;color:#94A3B8;margin-top:2px;">Rank {rk}{role_tag}</div>
          <div style="font-size:0.73rem;color:#E2E8F0;margin-top:6px;padding-top:6px;border-top:1px solid rgba(255,255,255,0.07);">
            <b>{ext.get('total_senior_matches', 0)} Senior Mat</b><br/>{career_quick}
          </div>
        </div>
        """
    )

st.markdown(f'<div class="compare-grid">{"".join(cards_html)}</div>', unsafe_allow_html=True)

tab_career, tab_pressure = st.tabs([
    f"1. Complete All-Format Career & Strong/Weak Points ({len(sub)} Players)",
    f"2. Competition Pack Pressure & Matchup Comparison (2022–2026 BBB)",
])

# ==============================================================================
# TAB 1: COMPLETE REAL ALL-FORMAT CAREER COMPARISON (ALL SELECTED PLAYERS)
# ==============================================================================
with tab_career:
    st.caption(
        f"Comparing {len(sub)} players simultaneously across verified 2026 All-Format Career Statistics "
        f"(Overall T20, IPL, T20I, List A/ODI & First-Class — retrieved {EXTERNAL_RETRIEVAL_DATE} from ESPNcricinfo / CricTracker / ICC / Wikipedia)."
    )

    if is_all20:
        # Cross-Role All-20 simultaneous comparison charts
        c_l, c_r = st.columns(2)
        with c_l:
            plot_m = sub.copy()
            plot_m["senior_mat"] = plot_m["player_name"].apply(lambda n: ext_map.get(n, {}).get("total_senior_matches", 0))
            plot_m["t20_mat"] = plot_m["player_name"].apply(lambda n: ext_map.get(n, {}).get("ext_matches", 0))
            plot_m = plot_m.sort_values("senior_mat", ascending=True)
            fig_m = go.Figure()
            fig_m.add_trace(
                go.Bar(
                    name="All-Format Senior Matches",
                    y=plot_m["player_name"],
                    x=plot_m["senior_mat"],
                    orientation="h",
                    marker_color=["#EA1A85" if r == "Batter" else "#3B82F6" for r in plot_m["role_pool"]],
                    text=plot_m["senior_mat"],
                    textposition="outside",
                    textfont=dict(color="#F8FAFC", size=10),
                )
            )
            style_plotly(fig_m, f"Total All-Format Career Matches ({len(sub)} Players · Pink=Batter, Blue=Bowler)", "Senior Matches", "", height=max(420, len(sub) * 26))
            st.plotly_chart(fig_m, width="stretch")

        with c_r:
            plot_r = sub.copy()
            plot_r["score_plot"] = plot_r["reliability_score"].fillna(0)
            plot_r = plot_r.sort_values("score_plot", ascending=True)
            fig_r = go.Figure()
            fig_r.add_trace(
                go.Bar(
                    name="Reliability Score (0–100)",
                    y=plot_r["player_name"],
                    x=plot_r["score_plot"],
                    orientation="h",
                    marker_color=["#EA1A85" if r == "Batter" else "#3B82F6" for r in plot_r["role_pool"]],
                    text=[f"{v:.1f}" if v > 0 else "0 BBB" for v in plot_r["score_plot"]],
                    textposition="outside",
                    textfont=dict(color="#F8FAFC", size=10),
                )
            )
            fig_r.update_xaxes(range=[0, 100])
            style_plotly(fig_r, f"Pressure Reliability Index ({len(sub)} Players · Pink=Batter, Blue=Bowler)", "Reliability Score (0–100)", "", height=max(420, len(sub) * 26))
            st.plotly_chart(fig_r, width="stretch")
    else:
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
                            fill="toself" if len(sub) <= 5 else "none",
                            name=row["player_name"],
                            line=dict(color=_color(idx), width=2.2),
                            opacity=0.80 if len(sub) > 5 else 0.68,
                        )
                    )
                rad_title = f"All-Format Batter Career Radar ({len(sub)} Batters)"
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
                            fill="toself" if len(sub) <= 5 else "none",
                            name=row["player_name"],
                            line=dict(color=_color(idx), width=2.2),
                            opacity=0.80 if len(sub) > 5 else 0.68,
                        )
                    )
                rad_title = f"All-Format Bowler Career Radar ({len(sub)} Bowlers)"

            fig_cr.update_layout(
                polar=dict(
                    bgcolor="#0E152B",
                    radialaxis=dict(visible=True, range=[0, 100], gridcolor="rgba(255,255,255,0.09)", tickfont=dict(color="#94A3B8", size=9.5)),
                    angularaxis=dict(gridcolor="rgba(255,255,255,0.09)", tickfont=dict(color="#F8FAFC", size=10.5)),
                ),
                legend=dict(orientation="h", yanchor="top", y=-0.12, xanchor="center", x=0.5),
            )
            style_plotly(fig_cr, rad_title, height=460)
            st.plotly_chart(fig_cr, width="stretch")

        with c_bar:
            fig_cb = go.Figure()
            if is_batter:
                p_names = sub["player_name"].tolist()
                fig_cb.add_trace(go.Bar(name="T20 Avg", x=p_names, y=[ext_map.get(n, {}).get("ext_avg") or 0 for n in p_names], marker_color="#EA1A85"))
                fig_cb.add_trace(go.Bar(name="List A Avg", x=p_names, y=[ext_map.get(n, {}).get("la_avg") or 0 for n in p_names], marker_color="#3B82F6"))
                fig_cb.add_trace(go.Bar(name="First-Class Avg", x=p_names, y=[ext_map.get(n, {}).get("fc_avg") or 0 for n in p_names], marker_color="#F5C542"))
                fig_cb.update_layout(barmode="group", legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="center", x=0.5))
                style_plotly(fig_cb, f"Multi-Format Batting Averages ({len(sub)} Batters)", "", "Batting Average", height=460)
            else:
                p_names = sub["player_name"].tolist()
                fig_cb.add_trace(go.Bar(name="T20 Wkts", x=p_names, y=[ext_map.get(n, {}).get("ext_wickets") or 0 for n in p_names], marker_color="#EA1A85"))
                fig_cb.add_trace(go.Bar(name="List A Wkts", x=p_names, y=[ext_map.get(n, {}).get("la_wickets") or 0 for n in p_names], marker_color="#3B82F6"))
                fig_cb.add_trace(go.Bar(name="First-Class Wkts", x=p_names, y=[ext_map.get(n, {}).get("fc_wickets") or 0 for n in p_names], marker_color="#F5C542"))
                fig_cb.update_layout(barmode="group", legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="center", x=0.5))
                style_plotly(fig_cb, f"Multi-Format Career Wickets ({len(sub)} Bowlers)", "", "Career Wickets", height=460)
            st.plotly_chart(fig_cb, width="stretch")

        # Additional clean T20 Strike Rate / Economy direct leaderboard bar when comparing many players
        fig_t20 = go.Figure()
        if is_batter:
            t20_df = pd.DataFrame([
                {"Player": n, "T20 SR": ext_map.get(n, {}).get("ext_sr") or 0, "T20 Runs": ext_map.get(n, {}).get("ext_runs") or 0}
                for n in sub["player_name"].tolist()
            ]).sort_values("T20 SR", ascending=True)
            fig_t20.add_trace(
                go.Bar(
                    y=t20_df["Player"],
                    x=t20_df["T20 SR"],
                    orientation="h",
                    marker_color="#EA1A85",
                    text=[f"SR {sr:.1f} ({r:,} runs)" for sr, r in zip(t20_df["T20 SR"], t20_df["T20 Runs"])],
                    textposition="outside",
                    textfont=dict(color="#F8FAFC", size=10.5),
                )
            )
            fig_t20.update_xaxes(range=[0, max(185, float(t20_df["T20 SR"].max()) + 30)])
            style_plotly(fig_t20, f"Overall Real T20 Career Strike Rate & Run Volume ({len(sub)} Batters)", "T20 Career Strike Rate", "", height=max(320, len(sub) * 34))
        else:
            t20_df = pd.DataFrame([
                {"Player": n, "T20 Econ": ext_map.get(n, {}).get("ext_econ") or 0, "T20 Wkts": ext_map.get(n, {}).get("ext_wickets") or 0}
                for n in sub["player_name"].tolist()
            ]).sort_values("T20 Econ", ascending=False)
            fig_t20.add_trace(
                go.Bar(
                    y=t20_df["Player"],
                    x=t20_df["T20 Econ"],
                    orientation="h",
                    marker_color="#3B82F6",
                    text=[f"Econ {ec:.2f} ({w} wkts)" if ec > 0 else "U19 / Domestic Only" for ec, w in zip(t20_df["T20 Econ"], t20_df["T20 Wkts"])],
                    textposition="outside",
                    textfont=dict(color="#F8FAFC", size=10.5),
                )
            )
            fig_t20.update_xaxes(range=[0, max(12.5, float(t20_df["T20 Econ"].max()) + 2.5)])
            style_plotly(fig_t20, f"Overall Real T20 Career Economy & Wickets ({len(sub)} Bowlers · Lower = Better)", "T20 Career Economy (rpo)", "", height=max(320, len(sub) * 34))
        st.plotly_chart(fig_t20, width="stretch")

    # Complete Real Career Matrix (auto-transposes for readability when comparing >4 players!)
    section_header(f"Complete All-Format Career Comparison Table ({len(sub)} Players)", "Sortable across all selected players")
    layout_opt = st.radio(
        "Table Layout",
        ["Players as Rows (Best for 5–20)", "Players as Columns (Best for 2–4)"],
        index=0 if len(sub) > 4 else 1,
        horizontal=True,
        key="cmp_tbl_orient_1",
    )

    row_records = []
    for _, r in sub.iterrows():
        pname = r["player_name"]
        rp = r["role_pool"]
        e = ext_map.get(pname, {})
        if rp == "Batter":
            t20_stat = f"{e.get('ext_matches', 0)}m, {e.get('ext_runs', 0):,}r @ {fmt_num(e.get('ext_avg'), 2)} (SR {fmt_num(e.get('ext_sr'), 1)})"
        else:
            t20_stat = f"{e.get('ext_matches', 0)}m, {e.get('ext_wickets', 0)}w @ {fmt_num(e.get('ext_avg'), 2)} (Econ {fmt_num(e.get('ext_econ'), 2)})"
        row_records.append({
            "Player": pname,
            "Role": rp,
            "Reliability": fmt_num(r.get("reliability_score"), 1),
            "All-Fmt Mat": str(e.get("total_senior_matches", 0)),
            "Overall T20": t20_stat,
            "IPL Career": str(e.get("ipl_summary", "—")),
            "T20I Career": str(e.get("t20i_summary", "—")),
            "List A / ODI": str(e.get("list_a_summary", "—")),
            "First-Class": str(e.get("fc_summary", "—")),
            "Role Fit": str(e.get("tactical_role", "—")),
            "Source": str(e.get("source", "—")),
        })
    career_df = pd.DataFrame(row_records)
    if layout_opt.startswith("Players as Columns"):
        t_df = career_df.set_index("Player").T.reset_index().rename(columns={"index": "Career Dimension"})
        st.dataframe(t_df, width="stretch", hide_index=True)
    else:
        st.dataframe(career_df, width="stretch", hide_index=True)

    # Side-by-Side Strong Points & Weak Points to Work On for ALL selected players
    section_header(f"Strong Points & Weak Points to Work On ({len(sub)} Players)", "Real career + ball-by-ball matchup strengths & coaching focus areas")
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
            <div class="player-card" style="border-left:4px solid {_color(idx)};padding:13px 16px;">
              <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;margin-bottom:4px;">
                <span style="font-family:Montserrat,sans-serif;font-weight:800;font-size:0.98rem;color:#F8FAFC;">{pname}</span>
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
            f"**Dataset Coverage Notice:** {', '.join(no_bbb)} have 0 ball-by-ball deliveries in the 2022–2026 CSV pack "
            f"(squad/bench entries only). Their verified multi-format careers & strong/weak points are compared in **Tab 1**."
        )

    if is_all20:
        valid_sub = sub[sub["has_data"] == True].copy()  # noqa: E712
        if len(valid_sub):
            valid_sub = valid_sub.sort_values("pressure_balls", ascending=True)
            fig_pb = go.Figure()
            fig_pb.add_trace(
                go.Bar(
                    y=valid_sub["player_name"],
                    x=valid_sub["pressure_balls"],
                    orientation="h",
                    marker_color=["#EA1A85" if r == "Batter" else "#3B82F6" for r in valid_sub["role_pool"]],
                    text=[f"{int(b)} pres balls (Score {s:.1f})" for b, s in zip(valid_sub["pressure_balls"], valid_sub["reliability_score"])],
                    textposition="outside",
                    textfont=dict(color="#F8FAFC", size=10),
                )
            )
            style_plotly(fig_pb, "Dataset Pressure Volume & Reliability Across All Ranked Players", "Pressure Balls (Moderate + High)", "", height=max(420, len(valid_sub) * 28))
            st.plotly_chart(fig_pb, width="stretch")

        bbb_rows = []
        for _, r in sub.iterrows():
            bbb_rows.append({
                "Player": r["player_name"],
                "Role": r["role_pool"],
                "Rank": f"#{int(r['rank'])}" if pd.notna(r["rank"]) else "—",
                "Reliability": fmt_num(r.get("reliability_score"), 1),
                "Status": str(r.get("reliability_status", "N/A")),
                "BBB Mat": str(int(r.get("matches", 0))),
                "Pres Balls": str(int(r.get("pressure_balls", 0))),
                "Pres SR / Econ": fmt_num(r.get("pressure_sr"), 1) if r["role_pool"] == "Batter" else fmt_num(r.get("pressure_econ"), 2),
                "Pres Dot%": fmt_num(r.get("pressure_dot_pct"), 1, "%"),
                "Pres Cons%": fmt_num(r.get("pressure_consistency_pct"), 1, "%"),
            })
        st.dataframe(pd.DataFrame(bbb_rows), width="stretch", hide_index=True)
    else:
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
                        fill="toself" if len(sub) <= 5 else "none",
                        name=row["player_name"],
                        line=dict(color=_color(idx), width=2.2),
                        opacity=0.80 if len(sub) > 5 else 0.68,
                    )
                )
            if has_any_radar:
                fig_radar.update_layout(
                    polar=dict(
                        bgcolor="#0E152B",
                        radialaxis=dict(visible=True, range=[0, 100], gridcolor="rgba(255,255,255,0.09)", tickfont=dict(color="#94A3B8", size=9.5)),
                        angularaxis=dict(gridcolor="rgba(255,255,255,0.09)", tickfont=dict(color="#F8FAFC", size=10.5)),
                    ),
                    legend=dict(orientation="h", yanchor="top", y=-0.12, xanchor="center", x=0.5),
                )
                style_plotly(fig_radar, "Pressure Reliability Component Radar (0–100)", height=460)
                st.plotly_chart(fig_radar, width="stretch")
            else:
                st.warning("Selected players have 0 ball-by-ball deliveries under active filters. View Tab 1 for verified career comparison.")

        with b_col:
            fig_match = go.Figure()
            valid_m = sub[sub["has_data"] == True]  # noqa: E712
            if len(valid_m):
                p_names = valid_m["player_name"].tolist()
                if is_batter:
                    fig_match.add_trace(go.Bar(name="vs Pace SR", x=p_names, y=valid_m["pace_sr"], marker_color="#3B82F6"))
                    fig_match.add_trace(go.Bar(name="vs Spin SR", x=p_names, y=valid_m["spin_sr"], marker_color="#EA1A85"))
                    fig_match.add_trace(go.Bar(name="Pressure SR", x=p_names, y=valid_m["pressure_sr"], marker_color="#F5C542"))
                    m_title, m_y = "vs Pace, vs Spin & Pressure Strike Rate (BBB)", "Strike Rate"
                else:
                    fig_match.add_trace(go.Bar(name="vs RHB Econ", x=p_names, y=valid_m["vs_rhb_econ"], marker_color="#3B82F6"))
                    fig_match.add_trace(go.Bar(name="vs LHB Econ", x=p_names, y=valid_m["vs_lhb_econ"], marker_color="#EA1A85"))
                    fig_match.add_trace(go.Bar(name="Pressure Econ", x=p_names, y=valid_m["pressure_econ"], marker_color="#F5C542"))
                    m_title, m_y = "vs RHB, vs LHB & Pressure Economy (Lower = Better)", "Economy Rate (rpo)"
                fig_match.update_layout(barmode="group", legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="center", x=0.5))
                style_plotly(fig_match, m_title, "", m_y, height=460)
                st.plotly_chart(fig_match, width="stretch")
            else:
                st.warning("No ball-by-ball matchup splits available for the selected players under active filters.")

        # Full Dataset Telemetry Table
        section_header(f"Dataset Telemetry Comparison ({len(sub)} Players · 2022–2026 BBB)", "Complete pressure, phase & matchup splits")
        t_rows = []
        for _, r in sub.iterrows():
            if is_batter:
                t_rows.append({
                    "Player": r["player_name"],
                    "Rank": f"#{int(r['rank'])}" if pd.notna(r["rank"]) else "—",
                    "Reliability": fmt_num(r.get("reliability_score"), 1),
                    "Mat/Inn": f"{int(r.get('matches', 0))}/{int(r.get('innings', 0))}",
                    "Runs (BF)": f"{int(r.get('runs', 0))} ({int(r.get('balls_faced', 0))}b)",
                    "Overall SR/Avg": f"{fmt_num(r.get('strike_rate'), 1)} / {fmt_num(r.get('average'), 1)}",
                    "Pres Sample": f"{int(r.get('pressure_balls', 0))}b ({int(r.get('pressure_innings', 0))} inn)",
                    "Pres SR/Avg": f"{fmt_num(r.get('pressure_sr'), 1)} / {fmt_num(r.get('pressure_avg'), 1)}",
                    "vs Pace SR": fmt_num(r.get("pace_sr"), 1),
                    "vs Spin SR": fmt_num(r.get("spin_sr"), 1),
                    "Top Dismissal": str(r.get("top_dismissal_mode") or "N/A"),
                })
            else:
                t_rows.append({
                    "Player": r["player_name"],
                    "Rank": f"#{int(r['rank'])}" if pd.notna(r["rank"]) else "—",
                    "Reliability": fmt_num(r.get("reliability_score"), 1),
                    "Mat/Spells": f"{int(r.get('matches', 0))}/{int(r.get('bowling_innings', 0))}",
                    "Overs / Wkts": f"{r.get('overs', '0.0')} / {int(r.get('wickets', 0))}w",
                    "Overall Econ": fmt_num(r.get("economy"), 2),
                    "Pres Sample": f"{int(r.get('pressure_balls', 0))}b ({int(r.get('pressure_spells', 0))} sp)",
                    "Pres Econ/Wkts": f"{fmt_num(r.get('pressure_econ'), 2)} / {int(r.get('pressure_wickets', 0))}w",
                    "vs RHB Econ": fmt_num(r.get("vs_rhb_econ"), 2),
                    "vs LHB Econ": fmt_num(r.get("vs_lhb_econ"), 2),
                    "Death Econ": fmt_num(r.get("death_econ"), 2),
                })
        bbb_df = pd.DataFrame(t_rows)
        if layout_opt.startswith("Players as Columns"):
            st.dataframe(bbb_df.set_index("Player").T.reset_index().rename(columns={"index": "Metric (BBB)"}), width="stretch", hide_index=True)
        else:
            st.dataframe(bbb_df, width="stretch", hide_index=True)

        # Pairwise Verdicts (top leader vs each other selected player, capped at top 5 comparisons for cleanliness)
        section_header("Evidence-Based Scouting Verdict", "Why the #1 candidate leads among the selected players")
        ranked_sub = sub.sort_values(by="reliability_score", ascending=False, na_position="last").reset_index(drop=True)
        top_r = ranked_sub.iloc[0].to_dict()
        for i in range(1, min(len(ranked_sub), 6)):
            other_r = ranked_sub.iloc[i].to_dict()
            expl = explain_ranking_pair(top_r, other_r, role="Batter" if is_batter else "Bowler")
            st.markdown(
                f"""
                <div class="insight-box" style="border-left-color:#EA1A85;">
                  <div style="font-weight:700;color:#F8FAFC;">Verdict #{i}: {top_r['player_name']} vs. {other_r['player_name']}</div>
                  <div style="font-size:0.85rem;color:#CBD5E1;margin-top:4px;line-height:1.5;">{expl}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
