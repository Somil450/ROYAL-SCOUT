"""
pages/6_Scouting_Board.py
Final IPL 2027 Scouting Board: Ranked Top 10 Batters & Top 10 Bowlers
with live configurable reliability weights, clean telemetry strips,
real-data Strong Points & Weak Points to Work On, and verified all-format context.
"""
import os
import sys
import pandas as pd
import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

st.set_page_config(page_title="Final Scouting Board | ROYAL SCOUT", page_icon="🏆", layout="wide")

from analysis.external_career_stats import (
    EXTERNAL_BATTER_STATS,
    EXTERNAL_BOWLER_STATS,
    get_external_batters_df,
    get_external_bowlers_df,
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
)

base, results, active_filters = render_sidebar_and_filters(show_weight_controls=True)
audit = base["audit"]
batters = results["batters"]
bowlers = results["bowlers"]

render_top_bar("FINAL SCOUTING BOARD", audit, active_filters)

st.info(
    "Use **Configure Reliability Weights** in the left sidebar to test weighting sensitivity. "
    "Reliability Index rankings are derived strictly from the 2022–2026 ball-by-ball dataset; "
    "verified 2026 All-Format Career stats plus Strong Points & Weak Points to Work On appear on every card."
)

# Board controls
f1, f2, f3, f4 = st.columns([1.2, 1.1, 1.1, 1.1])
with f1:
    sort_mode = st.selectbox(
        "Order Board By",
        ["Reliability Index (Default)", "Pressure Efficiency (SR / Econ)", "Pressure Sample Size"],
    )
with f2:
    min_pres_balls = st.slider("Minimum Pressure Balls", 0, 150, 0, step=10)
with f3:
    st.markdown("<div style='height:27px'></div>", unsafe_allow_html=True)
    bat_csv = (
        batters.drop(columns=["score_components", "strong_points", "weak_points_to_work"], errors="ignore")
        .merge(get_external_batters_df(), on="player_name", how="left")
        .to_csv(index=False)
        .encode("utf-8")
    )
    st.download_button("Export Batters CSV", bat_csv, "top10_batters_scouting_board.csv", "text/csv", width="stretch")
with f4:
    st.markdown("<div style='height:27px'></div>", unsafe_allow_html=True)
    bowl_csv = (
        bowlers.drop(columns=["score_components", "strong_points", "weak_points_to_work"], errors="ignore")
        .merge(get_external_bowlers_df(), on="player_name", how="left")
        .to_csv(index=False)
        .encode("utf-8")
    )
    st.download_button("Export Bowlers CSV", bowl_csv, "top10_bowlers_scouting_board.csv", "text/csv", width="stretch")


def _render_score_bar(score: float, color: str = "#EA1A85") -> str:
    if score is None or pd.isna(score):
        return '<div style="font-size:0.78rem;color:#94A3B8;">Unranked Empirically (0 BBB Deliveries — Evaluated via Verified Career Record)</div>'
    pct = max(0.0, min(100.0, float(score)))
    return (
        f'<div style="display:flex;align-items:center;gap:10px;">'
        f'  <div style="flex:1;height:8px;background:#0B1021;border-radius:6px;overflow:hidden;border:1px solid rgba(255,255,255,0.08);">'
        f'    <div style="width:{pct:.1f}%;height:100%;background:linear-gradient(90deg, #254AA5, {color});"></div>'
        f'  </div>'
        f'  <span style="font-family:Rajdhani,sans-serif;font-size:1.25rem;font-weight:700;color:#F8FAFC;min-width:52px;text-align:right;">{pct:.1f}</span>'
        f'</div>'
    )


def _render_board(df: pd.DataFrame, role: str) -> None:
    d = df.copy()
    if min_pres_balls > 0:
        d = d[d["pressure_balls"].fillna(0) >= min_pres_balls]
    if sort_mode == "Pressure Efficiency (SR / Econ)":
        if role == "Batter":
            d = d.sort_values("pressure_sr", ascending=False, na_position="last")
        else:
            d = d.sort_values("pressure_econ", ascending=True, na_position="last")
    elif sort_mode == "Pressure Sample Size":
        d = d.sort_values("pressure_balls", ascending=False, na_position="last")

    if len(d) == 0:
        st.warning("No players meet the minimum pressure-ball filter.")
        return

    for _, row in d.iterrows():
        has_sc = pd.notna(row["reliability_score"])
        rk_val = int(row["rank"]) if pd.notna(row["rank"]) else None
        rk_txt = f"#{rk_val}" if rk_val is not None else "—"

        if not has_sc:
            card_cls, badge_cls, ring = "data-unavailable", "rank-badge-na", "#F59E0B"
        elif rk_val == 1:
            card_cls, badge_cls, ring = "podium-card-gold", "rank-badge-gold", "#F5C542"
        elif rk_val == 2:
            card_cls, badge_cls, ring = "podium-card-pink", "rank-badge-pink", "#EA1A85"
        elif rk_val == 3:
            card_cls, badge_cls, ring = "podium-card-blue", "", "#3B82F6"
        else:
            card_cls, badge_cls, ring = "", "", "#EA1A85"

        avatar = player_avatar_html(row["player_name"], size=68, ring_color=ring)
        badge = status_badge_html(row["reliability_status"])
        bar_html = _render_score_bar(row["reliability_score"], "#EA1A85" if role == "Batter" else "#3B82F6")

        if role == "Batter":
            ext = EXTERNAL_BATTER_STATS.get(row["player_name"], {})
            pills = [
                (fmt_num(row["pressure_sr"], 1), "Pressure SR"),
                (fmt_num(row["pressure_avg"], 1), "Pressure Avg"),
                (f"{fmt_num(row.get('pace_sr'), 1)} / {fmt_num(row.get('spin_sr'), 1)}", "Pace / Spin SR"),
                (f"{int(row['pressure_balls'])}b ({int(row['pressure_innings'])} inn)", "Pressure Sample"),
                (f"{ext.get('ext_runs', 0):,}r @ {fmt_num(ext.get('ext_sr'), 1)}", f"Real T20 ({ext.get('ext_matches', 0)}m)"),
            ]
            career_strip = (
                f"<b>All-Format ({ext.get('total_senior_matches', 0)} Senior Mat):</b> "
                f"IPL: {ext.get('ipl_summary', '—')} &nbsp;·&nbsp; "
                f"List A: {ext.get('list_a_summary', '—')} &nbsp;·&nbsp; "
                f"FC: {ext.get('fc_summary', '—')}"
            )
        else:
            ext = EXTERNAL_BOWLER_STATS.get(row["player_name"], {})
            pills = [
                (fmt_num(row["pressure_econ"], 2), "Pressure Econ"),
                (f"{int(row['pressure_wickets'])}w", "Pressure Wkts"),
                (f"{fmt_num(row.get('vs_rhb_econ'), 2)} / {fmt_num(row.get('vs_lhb_econ'), 2)}", "RHB / LHB Econ"),
                (f"{int(row['pressure_balls'])}b ({int(row['pressure_spells'])} sp)", "Pressure Sample"),
                (f"{ext.get('ext_wickets', 0)}w @ {fmt_num(ext.get('ext_econ'), 2)}", f"Real T20 ({ext.get('ext_matches', 0)}m)"),
            ]
            career_strip = (
                f"<b>All-Format ({ext.get('total_senior_matches', 0)} Senior Mat):</b> "
                f"IPL: {ext.get('ipl_summary', '—')} &nbsp;·&nbsp; "
                f"List A: {ext.get('list_a_summary', '—')} &nbsp;·&nbsp; "
                f"FC: {ext.get('fc_summary', '—')}"
            )

        pill_html = "".join(
            f'<div class="stat-pill-box"><div class="stat-pill-val">{v}</div><div class="stat-pill-lbl">{l}</div></div>'
            for v, l in pills
        )
        sw_html = render_strengths_weaknesses_html(
            ext.get("strong_points", []),
            ext.get("weak_points_to_work", []),
        )

        st.markdown(
            f"""
            <div class="player-card {card_cls}" style="padding:18px 20px;">
              <div style="display:flex;flex-wrap:wrap;align-items:flex-start;gap:14px;">
                <div class="rank-badge {badge_cls}">{rk_txt}</div>
                {avatar}
                <div style="flex:1;min-width:260px;">
                  <div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;">
                    <span style="font-family:Montserrat,sans-serif;font-size:1.12rem;font-weight:800;color:#F8FAFC;">{row['player_name']}</span>
                    <span class="role-chip">{row['role_suitability']}</span>
                    {badge}
                  </div>
                  <div style="font-size:0.76rem;color:#94A3B8;margin-top:2px;">{row['nationality']} · {row['primary_role']}</div>
                  <div style="margin:7px 0 4px 0;">{bar_html}</div>
                </div>
              </div>
              <div class="stat-strip">{pill_html}</div>
              <div class="fc-pedigree-box" style="margin-top:4px;padding:8px 12px;font-size:0.79rem;">
                {career_strip}
              </div>
              {sw_html}
              <div class="why-pick-box">
                <div class="why-pick-title">Why We Choose {row['player_name']} — IPL 2027 Tactical Blueprint</div>
                {row['selection_justification']}
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


tab_bat, tab_bowl = st.tabs(["TOP 10 BATTERS — FINAL BOARD", "TOP 10 BOWLERS — FINAL BOARD"])

with tab_bat:
    section_header("Top 10 Batters — Pressure Reliability Board", "Ranked strictly by 2022–2026 ball-by-ball Reliability Index (0–100)")
    _render_board(batters, "Batter")

    valid_b = batters[batters["reliability_score"].notna()].reset_index(drop=True)
    if len(valid_b) >= 2:
        section_header("Pairwise Ranking Explainability (Batters)", "Why does Player A rank above Player B?")
        eb1, eb2 = st.columns(2)
        with eb1:
            p_a = st.selectbox("Higher-Ranked Batter", valid_b["player_name"].tolist(), index=0, key="exp_ba")
        with eb2:
            p_b = st.selectbox("Comparison Batter", valid_b["player_name"].tolist(), index=min(1, len(valid_b) - 1), key="exp_bb")
        if p_a != p_b:
            ra = valid_b[valid_b["player_name"] == p_a].iloc[0].to_dict()
            rb = valid_b[valid_b["player_name"] == p_b].iloc[0].to_dict()
            if (ra["reliability_score"] or 0) < (rb["reliability_score"] or 0):
                ra, rb = rb, ra
            st.markdown(f'<div class="insight-box">{explain_ranking_pair(ra, rb, role="Batter")}</div>', unsafe_allow_html=True)

with tab_bowl:
    section_header("Top 10 Bowlers — Pressure Reliability Board", "Includes verified 2026 all-format careers + strong/weak points for all 10 bowlers")
    _render_board(bowlers, "Bowler")

    valid_w = bowlers[bowlers["reliability_score"].notna()].reset_index(drop=True)
    if len(valid_w) >= 2:
        section_header("Pairwise Ranking Explainability (Bowlers)", "Why does Bowler A rank above Bowler B?")
        ew1, ew2 = st.columns(2)
        with ew1:
            w_a = st.selectbox("Higher-Ranked Bowler", valid_w["player_name"].tolist(), index=0, key="exp_wa")
        with ew2:
            w_b = st.selectbox("Comparison Bowler", valid_w["player_name"].tolist(), index=min(1, len(valid_w) - 1), key="exp_wb")
        if w_a != w_b:
            ra = valid_w[valid_w["player_name"] == w_a].iloc[0].to_dict()
            rb = valid_w[valid_w["player_name"] == w_b].iloc[0].to_dict()
            if (ra["reliability_score"] or 0) < (rb["reliability_score"] or 0):
                ra, rb = rb, ra
            st.markdown(f'<div class="insight-box">{explain_ranking_pair(ra, rb, role="Bowler")}</div>', unsafe_allow_html=True)
