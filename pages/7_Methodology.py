"""
pages/7_Methodology.py
Complete Methodology, Statistical Formulas, Data Audit, and Sensitivity Analysis
for Competition Judges.
"""
import os
import sys
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

st.set_page_config(page_title="Methodology & Data Audit | ROYAL SCOUT", page_icon="📐", layout="wide")

from analysis.constants import COLORS, PressureConfig
from analysis.reliability_model import sample_size_adjustment
from ui_components import (
    metric_card,
    render_sidebar_and_filters,
    render_top_bar,
    section_header,
    style_plotly,
)

base, results, active_filters = render_sidebar_and_filters(show_weight_controls=False)
audit = base["audit"]
registry = base["registry"]
bat_sens = results["batter_sensitivity"]
bowl_sens = results["bowler_sensitivity"]

render_top_bar("METHODOLOGY & DATA AUDIT", audit, active_filters)

# ── Section 1: Empirical Data Audit ────────────────────────────────────────────
section_header("1. Empirical Dataset Audit", "Every count is computed directly from the six supplied CSVs — zero hardcoded figures")

a1, a2, a3, a4, a5 = st.columns(5)
with a1:
    metric_card("Total Matches", f"{audit['total_matches_metadata']:,}", f"{audit['total_matches_with_bbb']:,} with BBB ({audit['missing_bbb_matches_count']} missing)", accent="pink")
with a2:
    metric_card("Total Deliveries", f"{audit['total_deliveries']:,}", f"{audit['super_over_deliveries']} Super Over balls", accent="blue")
with a3:
    metric_card("Competitions", f"{audit['total_competitions']:,}", f"{audit['ipl_competitions_count']} IPL · {audit['total_competitions'] - audit['ipl_competitions_count']} T20I/T20", accent="pink")
with a4:
    metric_card("Teams & Players", f"{audit['total_players']:,}", f"across {audit['total_teams']} unique teams", accent="blue")
with a5:
    metric_card("Date Span", f"{audit['earliest_date'][:4]}–{audit['latest_date'][:4]}", f"{audit['earliest_date']} → {audit['latest_date']}", accent="pink")

col_aud1, col_aud2 = st.columns(2)
with col_aud1:
    st.markdown("##### Duplicate & Relational Integrity Audit")
    dup_df = pd.DataFrame(
        [
            {"Check": "Exact Duplicate Rows (ball_by_ball.csv)", "Count": audit["duplicates"]["ball_by_ball_exact_rows"]},
            {"Check": "Duplicate Delivery Keys (match, inn, over, ball)", "Count": audit["duplicates"]["ball_by_ball_delivery_key"]},
            {"Check": "Exact Duplicate Rows (matches.csv)", "Count": audit["duplicates"]["matches_exact_rows"]},
            {"Check": "Exact Duplicate Rows (playing_eleven.csv)", "Count": audit["duplicates"]["playing_eleven_exact_rows"]},
            {"Check": "Homonymous Player Names (Same Name, Distinct IDs)", "Count": audit["homonymous_player_names_count"]},
            {"Check": "Unmatched striker_id not in player mapping", "Count": audit["unmatched_player_ids"]["bbb_striker_ids_not_in_ctpm"]},
            {"Check": "Unmatched bowler_id not in player mapping", "Count": audit["unmatched_player_ids"]["bbb_bowler_ids_not_in_ctpm"]},
            {"Check": "Matches with DLS Revised Target", "Count": audit["missing_records"]["matches_dls_revised_target"]},
            {"Check": "Matches Missing Ball-by-Ball Records", "Count": audit["missing_bbb_matches_count"]},
        ]
    )
    st.dataframe(dup_df, width="stretch", hide_index=True)

with col_aud2:
    st.markdown("##### Extras & Dismissal Taxonomy Audit")
    ex_df = pd.DataFrame(
        [{"Extras Type": k, "Deliveries": v} for k, v in audit["extras_breakdown"].items()]
    )
    dm_df = pd.DataFrame(
        [{"Dismissal Type": k, "Count": v} for k, v in audit["dismissals_breakdown"].items()]
    )
    e1, e2 = st.columns(2)
    with e1:
        st.dataframe(ex_df, width="stretch", hide_index=True)
    with e2:
        st.dataframe(dm_df, width="stretch", hide_index=True)

with st.expander(f"Inspect {audit['missing_bbb_matches_count']} Matches Present in matches.csv Without Ball-by-Ball Data"):
    st.dataframe(pd.DataFrame(audit["missing_bbb_details"]), width="stretch", hide_index=True)

with st.expander(f"Inspect {audit['homonymous_player_names_count']} Homonymous Player Names (Why All Joins Use player_id)"):
    st.write(
        "The following player names map to **multiple distinct `player_id` values** in `competition_team_player_mapping.csv`. "
        "ROYAL SCOUT strictly resolves and joins on `player_id` — never merging records by string name alone:"
    )
    st.code(", ".join(audit["homonymous_player_names"]))

# ── Section 2: Data Cleaning & Cricket Statistical Formulas ────────────────────
section_header("2. Data Cleaning, Joins & Statistical Formulas", "Exact cricket-law accounting verified against raw records")

st.markdown(
    """
    <div class="formula-box">
      <b>Relational Join Architecture:</b><br/>
      • <code>ball_by_ball.csv</code> joined to <code>matches.csv</code> on <code>match_id</code> (LEFT JOIN) and to <code>competitions.csv</code> on <code>comp_id</code>.<br/>
      • All 20 shortlist players resolved to verified unique <code>player_id</code> via normalized exact matching (resolving punctuation alias <code>M. Shahrukh Khan → M Shahrukh Khan [ID 3782]</code>).<br/>
      • Matches played combine <code>playing_eleven.csv</code> where <code>is_played == True</code> (excluding 8,667 unused bench rows) with active ball-by-ball appearances.<br/><br/>
      <b>Extras &amp; Delivery Rules (Audited Against Dataset Taxonomy):</b><br/>
      • <b>Legal Delivery (Bowler):</b> <code>extras_type NOT IN {'wide', 'Overstep', 'other'}</code>. Both <code>Overstep</code> (576 rows) and <code>other</code> (264 rows) represent re-bowled no-balls.<br/>
      • <b>Ball Faced (Batter):</b> <code>extras_type != 'wide'</code> (batters face no-balls, byes, leg-byes, and normal deliveries; wides do not count as balls faced).<br/>
      • <b>Bowler Runs Conceded:</b> <code>runs + extras1_runs</code> ONLY when <code>extras_type IN {'wide', 'Overstep', 'other'}</code>. Byes, leg-byes, Penalty (1 row), and <code>extras_2_runs</code> (byes off no-balls) are excluded.<br/>
      • <b>Bowler-Credited Wickets:</b> <code>is_wicket == True</code> AND <code>dismissal_type IN {'Caught', 'Bowled', 'LBW', 'Stump', 'Hit Wicket'}</code>. Excludes <code>RunOut</code>, <code>Retire Out</code>, <code>Obstracting/Obstructing the field</code>.<br/>
      • <b>Batter Dismissals:</b> Uses <code>dismissed_player_id == player_id</code> so non-striker run-outs are attributed to the dismissed batter, not the striker.
    </div>
    """,
    unsafe_allow_html=True,
)

f_c1, f_c2 = st.columns(2)
with f_c1:
    st.markdown("##### Batting Formulas")
    st.latex(r"\text{Batting Strike Rate} = \frac{\text{Runs}}{\text{Balls Faced}} \times 100")
    st.latex(r"\text{Batting Average} = \frac{\text{Runs}}{\text{Dismissals}}")
    st.latex(r"\text{Boundary \%} = \frac{\text{Fours} + \text{Sixes}}{\text{Balls Faced}} \times 100")
    st.latex(r"\text{Dot-Ball \%} = \frac{\text{Zero-Run Balls Faced}}{\text{Balls Faced}} \times 100")

with f_c2:
    st.markdown("##### Bowling Formulas")
    st.latex(r"\text{Bowling Economy} = \frac{\text{Bowler Runs Conceded}}{\text{Legal Balls}} \times 6")
    st.latex(r"\text{Bowling Average} = \frac{\text{Bowler Runs Conceded}}{\text{Bowler-Credited Wickets}}")
    st.latex(r"\text{Bowling Strike Rate} = \frac{\text{Legal Balls}}{\text{Bowler-Credited Wickets}}")
    st.latex(r"\text{Boundary Prevention \%} = 100 - \left(\frac{\text{Boundary Balls Conceded}}{\text{Legal Balls}} \times 100\right)")

# ── Section 3: Match-Context Pressure Definitions ──────────────────────────────
section_header("3. Match-Context Pressure Engine", "Strictly pre-delivery state — never naive overs 16–20 labelling")

cfg = PressureConfig()
pres_rules = pd.DataFrame(
    [
        {"Innings": "Innings 2 (Chasing)", "Category": "High Pressure", "Trigger Conditions": f"RRR ≥ {cfg.chase_high_rrr} with ≤ {cfg.chase_high_max_balls_rem} balls left & ≥ {cfg.chase_min_runs_high} needed; OR RRR ≥ {cfg.chase_extreme_rrr}; OR ≤ {cfg.chase_crunch_balls_rem} balls left with RRR ≥ {cfg.chase_crunch_rrr}; OR ≤ {cfg.chase_collapse_wkts_rem} wkts left with RRR ≥ {cfg.chase_collapse_rrr}; OR ≤ {cfg.chase_tail_wkts_rem} wkts left with RRR ≥ {cfg.chase_tail_rrr}; OR final over needing 4–24 runs."},
        {"Innings": "Innings 2 (Chasing)", "Category": "Moderate Pressure", "Trigger Conditions": f"Not High, and: RRR ≥ {cfg.chase_mod_rrr} with ≤ {cfg.chase_mod_max_balls_rem} balls left & ≥ {cfg.chase_min_runs_mod} needed; OR steep chase RRR ≥ 9.5 (any over, ≥ 10 needed); OR ≤ {cfg.chase_mod_wkts_rem} wkts left & RRR ≥ {cfg.chase_mod_wkts_rrr}; OR ≤ {cfg.chase_mod_late_balls_rem} balls left & RRR ≥ {cfg.chase_mod_late_rrr}."},
        {"Innings": "Innings 2 (Chasing)", "Category": "Normal", "Trigger Conditions": "Comfortable chase state (e.g., needing 5 runs from 30 balls → RRR = 1.0 → Normal, zero artificial death-over pressure)."},
        {"Innings": "Innings 1 (Setting)", "Category": "High Pressure", "Trigger Conditions": f"Collapse state (≥{cfg.inn1_pp_collapse_wkts} down in PP, ≥{cfg.inn1_mid_collapse_wkts} by ov 10, ≥{cfg.inn1_late_collapse_wkts} by ov 15); OR overs {cfg.inn1_death_start_over}–20 when ≥5 down, CRR < {cfg.inn1_death_low_crr}, knockout match, or ≥5 wkts left & launching at CRR ≥ {cfg.inn1_death_launch_crr}."},
        {"Innings": "Innings 1 (Setting)", "Category": "Moderate Pressure", "Trigger Conditions": "Early pressure (2 down in PP, 3 down by ov 12) or non-high death overs (16–20)."},
        {"Innings": "Innings 3 & 4", "Category": "High Pressure", "Trigger Conditions": "Super Over deliveries are universally classified as High Pressure."},
    ]
)
st.dataframe(pres_rules, width="stretch", hide_index=True)

# ── Section 4: Reliability Index & Empirical Bayes Shrinkage ───────────────────
section_header("4. Reliability Index (0–100) & Sample-Size Adjustment", "Preventing small samples from gaming the leaderboard")

r_c1, r_c2 = st.columns([1.2, 1.0])
with r_c1:
    st.markdown(
        """
        <div class="formula-box">
          <b>Batter Reliability Weights (Configurable):</b><br/>
          Pressure SR (25%) · Pressure Avg (20%) · Dot-Ball Control [inverted] (15%) · Boundary Production (15%) · Consistency [Laplace-smoothed] (15%) · Sample Reliability (10%).<br/><br/>
          <b>Bowler Reliability Weights (Configurable):</b><br/>
          Pressure Economy [inverted] (25%) · Wickets under Pressure [per 24 balls] (20%) · Pressure Dot% (15%) · Boundary Prevention (15%) · Consistency [Laplace-smoothed] (15%) · Sample Reliability (10%).<br/><br/>
          <b>Empirical Bayes Shrinkage Formula:</b><br/>
          Each component is linearly normalized to [0, 100] against T20 domain bounds. We then shrink raw weighted score toward a conservative prior (<code>P = 38.0</code>) based on pressure ball volume <code>n</code>:
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.latex(r"c(n) = \frac{n}{n + k}, \qquad \text{Reliability} = c(n) \cdot S_{\text{raw}} + \big(1 - c(n)\big) \cdot \min(38,\; S_{\text{raw}})")
    st.caption("k = 55 pressure balls for Batters; k = 60 legal pressure balls for Bowlers. Players with n = 0 return None (Insufficient Data) — never 0 or 100.")

with r_c2:
    xs = list(range(0, 320, 10))
    ys_bat = [sample_size_adjustment(n, 55.0) * 100.0 for n in xs]
    ys_bowl = [sample_size_adjustment(n, 60.0) * 100.0 for n in xs]
    fig_sh = go.Figure()
    fig_sh.add_trace(go.Scatter(x=xs, y=ys_bat, name="Batter Credibility (k=55)", line=dict(color=COLORS["pink"], width=3)))
    fig_sh.add_trace(go.Scatter(x=xs, y=ys_bowl, name="Bowler Credibility (k=60)", line=dict(color=COLORS["royal_blue"], width=3)))
    fig_sh.add_vline(x=60, line_dash="dash", line_color="#F39C12", annotation_text="Reliable Threshold (60b)")
    style_plotly(fig_sh, "Empirical Bayes Credibility Curve vs. Sample Size", "Pressure Balls Faced / Bowled", "Credibility Weight (%)", height=320)
    st.plotly_chart(fig_sh, width="stretch")

# ── Section 5: Weight Sensitivity Analysis ─────────────────────────────────────
section_header("5. Ranking Sensitivity Analysis", "Testing rank stability across 5 distinct weight profiles")

s1, s2 = st.columns(2)
with s1:
    st.markdown("##### Batter Rank Sensitivity Across 5 Weight Scenarios")
    b_s_cols = [c for c in bat_sens.columns if c.endswith(" Rank") or c in ("player_name", "Rank Spread")]
    st.dataframe(bat_sens[b_s_cols], width="stretch", hide_index=True)

with s2:
    st.markdown("##### Bowler Rank Sensitivity Across 5 Weight Scenarios")
    w_s_cols = [c for c in bowl_sens.columns if c.endswith(" Rank") or c in ("player_name", "Rank Spread")]
    st.dataframe(bowl_sens[w_s_cols], width="stretch", hide_index=True)

# ── Section 6: Limitations, Potential Biases & Reproducibility ─────────────────
section_header("6. Limitations, Biases & Reproducibility", "Transparent disclosure for competition evaluation")

st.markdown(
    """
    <div class="insight-box" style="border-left-color:#F39C12;">
      <b>Key Limitations &amp; Potential Biases:</b>
      <ul>
        <li><b>Zero-Delivery Squad Members:</b> Chama Milind (ID 3479), Shivam Shukla (ID 56800), and Naman Tiwari (ID 45965) appear in squad / bench tables only with 0 deliveries bowled in the supplied 2022–2026 ball-by-ball files. Danish Malewar (ID 48953) has only 5 balls faced (1 pressure ball). They are transparently flagged rather than imputed.</li>
        <li><b>Format &amp; Opposition Heterogeneity:</b> The dataset spans IPL and bilateral/ICC T20I matches across diverse venues and opposition tiers. Global format filters on the sidebar allow isolating IPL-only vs. T20I-only records.</li>
        <li><b>Role Asymmetry:</b> Top-order batters (e.g., Anmolpreet Singh, Abishek Porel) naturally face fewer late-chase high-RRR balls than finishers (e.g., M. Shahrukh Khan), while Powerplay bowlers (Deepak Chahar) face different scoring baselines than middle-over spinners (Wanindu Hasaranga). Phase splits are provided alongside overall pressure scores to control for role context.</li>
        <li><b>Missing Ball-by-Ball Matches:</b> 16 of 883 metadata matches lack ball-by-ball rows (primarily abandoned/no-result fixtures) and are excluded from delivery aggregates.</li>
        <li><b>Reproducibility:</b> All transformations reside in modular Python files under <code>analysis/</code>, tested by <code>pytest tests/ -v</code>, with raw proprietary CSVs excluded from Git via <code>.gitignore</code>.</li>
      </ul>
    </div>
    """,
    unsafe_allow_html=True,
)
