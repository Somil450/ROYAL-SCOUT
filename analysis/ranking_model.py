"""
analysis/ranking_model.py
Generates transparent, evidence-backed Batter and Bowler Top-10 rankings,
data-driven strengths/weaknesses/role suitability/selection justifications,
pairwise ranking explanations, and multi-scenario weight sensitivity analysis.
"""
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd

from analysis.constants import (
    DEFAULT_BATTER_WEIGHTS,
    DEFAULT_BOWLER_WEIGHTS,
    EXTERNAL_BIO,
)
from analysis.external_career_stats import (
    EXTERNAL_BATTER_STATS,
    EXTERNAL_BOWLER_STATS,
)
from analysis.reliability_model import (
    calculate_batter_reliability,
    calculate_bowler_reliability,
)


def _batter_narrative(row: Dict[str, Any], breakdown: Dict[str, Any]) -> Dict[str, str]:
    """Generate strictly data-derived strengths, weaknesses, role suitability, and justification."""
    if not row.get("has_data") or breakdown.get("final_score") is None:
        ext_meta = EXTERNAL_BATTER_STATS.get(row["player_name"], {})
        return {
            "key_strength": ext_meta.get("highlights", "Not available in supplied dataset"),
            "main_risk": ext_meta.get("tactical_risk", "No ball-by-ball batting appearances in supplied dataset"),
            "role_suitability": ext_meta.get("tactical_role", EXTERNAL_BIO.get(row["player_name"], {}).get("primary_role", "Batter")),
            "selection_justification": ext_meta.get(
                "why_we_pick",
                f"{row['player_name']} has no recorded batting deliveries in the supplied 2022-2026 ball-by-ball dataset.",
            ),
            "data_summary_line": "0 deliveries in active filter slice.",
            "fc_included": bool(ext_meta.get("fc_included", False)),
            "fc_scope": ext_meta.get("fc_scope", ""),
            "fc_summary": ext_meta.get("fc_summary", ""),
            "strong_points": list(ext_meta.get("strong_points", [])),
            "weak_points_to_work": list(ext_meta.get("weak_points_to_work", [])),
        }

    strengths = []
    risks = []

    p_sr = row.get("pressure_sr")
    n_sr = row.get("normal_sr")
    p_dot = row.get("pressure_dot_pct")
    p_bnd = row.get("pressure_boundary_pct")
    p_balls = int(row.get("pressure_balls", 0) or 0)
    p_inn = int(row.get("pressure_innings", 0) or 0)
    p_runs = int(row.get("pressure_runs", 0) or 0)
    p_cons = row.get("pressure_consistency_pct")
    death_sr = row.get("death_sr")
    pp_sr = row.get("powerplay_sr")
    sr_delta = row.get("pressure_vs_normal_sr_delta")

    if p_sr is not None and p_sr >= 145:
        strengths.append(f"Explosive pressure scoring (SR {p_sr:.1f})")
    elif p_sr is not None and p_sr >= 130:
        strengths.append(f"Strong pressure strike rate ({p_sr:.1f})")
    elif p_sr is not None and p_sr < 115:
        risks.append(f"Sub-par pressure strike rate ({p_sr:.1f})")

    if sr_delta is not None and sr_delta >= 5:
        strengths.append(f"Elevates tempo under pressure (+{sr_delta:.1f} SR vs normal)")
    elif sr_delta is not None and sr_delta <= -10:
        risks.append(f"Strike rate drops under pressure ({sr_delta:.1f} vs normal)")

    if p_bnd is not None and p_bnd >= 19:
        strengths.append(f"High pressure boundary rate ({p_bnd:.1f}%)")
    elif p_bnd is not None and p_bnd < 13:
        risks.append(f"Limited boundary output under pressure ({p_bnd:.1f}%)")

    if p_dot is not None and p_dot <= 32:
        strengths.append(f"Low pressure dot-ball rate ({p_dot:.1f}%)")
    elif p_dot is not None and p_dot >= 42:
        risks.append(f"High pressure dot-ball rate ({p_dot:.1f}%)")

    if p_cons is not None and p_cons >= 55:
        strengths.append(f"Consistent pressure output ({p_cons:.0f}% positive innings)")
    elif p_cons is not None and p_cons < 40:
        risks.append(f"Volatile across pressure innings ({p_cons:.0f}% positive)")

    if p_balls < 30:
        risks.append(f"Very small pressure sample ({p_balls} balls, {p_inn} inn)")
    elif p_balls < 60:
        risks.append(f"Moderate pressure sample ({p_balls} balls)")

    if not strengths:
        strengths.append(f"Steady contributor ({p_runs} runs in {p_balls} pressure balls)")
    if not risks:
        risks.append("Monitor against high-pace / death matchups")

    pos = row.get("typical_batting_pos")
    if pos is not None and pos <= 3:
        role_fit = f"Top-Order Anchor / Aggressor (typical pos #{pos})"
    elif pos is not None and pos <= 5:
        role_fit = f"Middle-Order Stabilizer / Enforcer (typical pos #{pos})"
    elif pos is not None:
        role_fit = f"Lower-Middle Finisher (typical pos #{pos})"
    else:
        role_fit = EXTERNAL_BIO.get(row["player_name"], {}).get("primary_role", "Batter")

    score = breakdown["final_score"]
    status = breakdown["status"]
    sr_txt = f"{p_sr:.1f}" if p_sr is not None else "N/A"
    dot_txt = f"{p_dot:.1f}%" if p_dot is not None else "N/A"
    bnd_txt = f"{p_bnd:.1f}%" if p_bnd is not None else "N/A"
    delta_txt = f"{sr_delta:+.1f}" if sr_delta is not None else "N/A"

    just = (
        f"Reliability Index {score:.1f}/100 ({status}): {p_runs} runs off {p_balls} pressure balls "
        f"({p_inn} inn) at SR {sr_txt} (vs Normal delta: {delta_txt}), dot% {dot_txt}, boundary% {bnd_txt}."
    )
    if death_sr is not None and row.get("death_balls", 0) >= 20:
        just += f" Death-over SR: {death_sr:.1f}."
    elif pp_sr is not None and row.get("powerplay_balls", 0) >= 20:
        just += f" Powerplay SR: {pp_sr:.1f}."

    ext_meta = EXTERNAL_BATTER_STATS.get(row["player_name"], {})
    why_we_pick = ext_meta.get("why_we_pick") or just
    tactical_role = ext_meta.get("tactical_role") or role_fit
    tactical_risk = ext_meta.get("tactical_risk") or "; ".join(risks[:2])

    return {
        "key_strength": "; ".join(strengths[:2]),
        "main_risk": tactical_risk,
        "role_suitability": tactical_role,
        "selection_justification": why_we_pick,
        "data_summary_line": just,
        "fc_included": bool(ext_meta.get("fc_included", False)),
        "fc_scope": ext_meta.get("fc_scope", ""),
        "fc_summary": ext_meta.get("fc_summary", ""),
        "strong_points": list(ext_meta.get("strong_points", [])),
        "weak_points_to_work": list(ext_meta.get("weak_points_to_work", [])),
    }


def _bowler_narrative(row: Dict[str, Any], breakdown: Dict[str, Any]) -> Dict[str, str]:
    """Generate strictly data-derived strengths, weaknesses, role suitability, and justification."""
    if not row.get("has_data") or breakdown.get("final_score") is None:
        ext_meta = EXTERNAL_BOWLER_STATS.get(row["player_name"], {})
        return {
            "key_strength": ext_meta.get("highlights", "Not available in supplied dataset"),
            "main_risk": ext_meta.get("tactical_risk", "No ball-by-ball bowling appearances in supplied dataset"),
            "role_suitability": ext_meta.get("tactical_role", EXTERNAL_BIO.get(row["player_name"], {}).get("primary_role", "Bowler")),
            "selection_justification": ext_meta.get(
                "why_we_pick",
                f"{row['player_name']} appears in squad/bench records only with 0 deliveries bowled in the supplied 2022-2026 ball-by-ball dataset.",
            ),
            "data_summary_line": "0 deliveries in supplied 2022–2026 ball-by-ball CSVs (Unranked empirically).",
            "fc_included": bool(ext_meta.get("fc_included", False)),
            "fc_scope": ext_meta.get("fc_scope", ""),
            "fc_summary": ext_meta.get("fc_summary", ""),
            "strong_points": list(ext_meta.get("strong_points", [])),
            "weak_points_to_work": list(ext_meta.get("weak_points_to_work", [])),
        }

    strengths = []
    risks = []

    p_econ = row.get("pressure_econ")
    p_wkts = int(row.get("pressure_wickets", 0) or 0)
    p_w24 = row.get("pressure_wickets_per_24")
    p_dot = row.get("pressure_dot_pct")
    p_bprev = row.get("pressure_boundary_prevention")
    p_balls = int(row.get("pressure_balls", 0) or 0)
    p_spells = int(row.get("pressure_spells", 0) or 0)
    p_cons = row.get("pressure_consistency_pct")
    death_econ = row.get("death_econ")
    pp_econ = row.get("powerplay_econ")
    e_delta = row.get("econ_delta_normal_minus_pressure")

    if p_econ is not None and p_econ <= 8.0:
        strengths.append(f"Elite pressure containment (Econ {p_econ:.2f})")
    elif p_econ is not None and p_econ <= 9.0:
        strengths.append(f"Controlled pressure economy ({p_econ:.2f})")
    elif p_econ is not None and p_econ >= 10.0:
        risks.append(f"Expensive under pressure (Econ {p_econ:.2f})")

    if p_w24 is not None and p_w24 >= 1.6:
        strengths.append(f"Proven pressure wicket-taker ({p_wkts} wkts; {p_w24:.2f}/4 ov)")
    elif p_w24 is not None and p_w24 < 0.8:
        risks.append(f"Low strike rate under pressure ({p_wkts} wkts in {p_balls} balls)")

    if p_dot is not None and p_dot >= 38:
        strengths.append(f"High pressure dot-ball squeeze ({p_dot:.1f}%)")
    elif p_dot is not None and p_dot < 30:
        risks.append(f"Low pressure dot-ball rate ({p_dot:.1f}%)")

    if p_bprev is not None and p_bprev >= 85:
        strengths.append(f"Strong boundary prevention ({p_bprev:.1f}%)")
    elif p_bprev is not None and p_bprev < 80:
        risks.append(f"Concedes frequent boundaries under pressure ({100 - p_bprev:.1f}%)")

    if e_delta is not None and e_delta >= 0.4:
        strengths.append(f"Tightens economy under pressure ({e_delta:+.2f} better than normal)")
    elif e_delta is not None and e_delta <= -1.2:
        risks.append(f"Economy rises sharply under pressure ({-e_delta:+.2f} rpo worse)")

    if p_balls < 30:
        risks.append(f"Very small pressure sample ({p_balls} balls, {p_spells} spells)")
    elif p_balls < 60:
        risks.append(f"Limited pressure sample ({p_balls} balls)")

    if not strengths:
        strengths.append(f"Functional pressure option ({p_wkts} wkts in {p_balls} pressure balls)")
    if not risks:
        risks.append("Manage matchups in high-scoring venues")

    # Role suitability from phase ball distribution
    pp_b = int(row.get("powerplay_balls", 0) or 0)
    mid_b = int(row.get("middle_balls", 0) or 0)
    death_b = int(row.get("death_balls", 0) or 0)
    tot_b = max(1, pp_b + mid_b + death_b)
    if pp_b / tot_b >= 0.45:
        role_fit = "Powerplay Swing / Strike Specialist"
    elif mid_b / tot_b >= 0.50:
        role_fit = "Middle-Overs Control & Wicket-Taker"
    elif death_b / tot_b >= 0.35:
        role_fit = "Death-Overs & High-Leverage Specialist"
    else:
        role_fit = "Multi-Phase / All-Stage Bowler"

    score = breakdown["final_score"]
    status = breakdown["status"]
    econ_txt = f"{p_econ:.2f}" if p_econ is not None else "N/A"
    dot_txt = f"{p_dot:.1f}%" if p_dot is not None else "N/A"
    bprev_txt = f"{p_bprev:.1f}%" if p_bprev is not None else "N/A"
    just = (
        f"Reliability Index {score:.1f}/100 ({status}): {p_wkts} wkts in {p_balls} legal pressure balls "
        f"({p_spells} spells) at Econ {econ_txt}, dot% {dot_txt}, boundary prevention {bprev_txt}."
    )
    if death_econ is not None and death_b >= 18:
        just += f" Death Econ: {death_econ:.2f}."
    elif pp_econ is not None and pp_b >= 18:
        just += f" Powerplay Econ: {pp_econ:.2f}."

    ext_meta = EXTERNAL_BOWLER_STATS.get(row["player_name"], {})
    why_we_pick = ext_meta.get("why_we_pick") or just
    tactical_role = ext_meta.get("tactical_role") or role_fit
    tactical_risk = ext_meta.get("tactical_risk") or "; ".join(risks[:2])

    return {
        "key_strength": "; ".join(strengths[:2]),
        "main_risk": tactical_risk,
        "role_suitability": tactical_role,
        "selection_justification": why_we_pick,
        "data_summary_line": just,
        "fc_included": bool(ext_meta.get("fc_included", False)),
        "fc_scope": ext_meta.get("fc_scope", ""),
        "fc_summary": ext_meta.get("fc_summary", ""),
        "strong_points": list(ext_meta.get("strong_points", [])),
        "weak_points_to_work": list(ext_meta.get("weak_points_to_work", [])),
    }


def rank_batters(
    batter_stats: pd.DataFrame,
    weights: Optional[Dict[str, float]] = None,
) -> pd.DataFrame:
    """Score and rank all 10 shortlisted batters; keep insufficient-data players unranked at bottom."""
    rows = []
    for _, r in batter_stats.iterrows():
        rd = r.to_dict()
        score, bd = calculate_batter_reliability(rd, weights=weights)
        narr = _batter_narrative(rd, bd)
        rd["reliability_score"] = score
        rd["raw_reliability_score"] = bd["raw_score"]
        rd["sample_credibility"] = bd["credibility"]
        rd["reliability_status"] = bd["status"]
        rd["is_provisional"] = bd["is_provisional"]
        rd["sample_warning"] = bd["sample_warning"]
        rd["score_components"] = bd["components"]
        rd.update(narr)
        bio = EXTERNAL_BIO.get(rd["player_name"], {})
        rd["nationality"] = bio.get("nationality", "Not available in supplied dataset.")
        rd["primary_role"] = bio.get("primary_role", "Batter")
        rd["batting_style_bio"] = bio.get("batting_style", "Not available in supplied dataset.")
        rd["bowling_style_bio"] = bio.get("bowling_style", "Not applicable")
        rows.append(rd)

    df = pd.DataFrame(rows)
    # Sort: valid scores descending (reliable first if tie, then pressure_balls), unranked at bottom
    df["_sort_has"] = df["reliability_score"].notna().astype(int)
    df["_sort_score"] = df["reliability_score"].fillna(-1.0)
    df["_sort_balls"] = df["pressure_balls"].fillna(0)
    df = df.sort_values(
        by=["_sort_has", "_sort_score", "_sort_balls"],
        ascending=[False, False, False],
    ).reset_index(drop=True)

    ranks = []
    r_counter = 1
    for _, row in df.iterrows():
        if pd.notna(row["reliability_score"]):
            ranks.append(r_counter)
            r_counter += 1
        else:
            ranks.append(None)
    df["rank"] = ranks
    df.drop(columns=["_sort_has", "_sort_score", "_sort_balls"], inplace=True)
    return df


def rank_bowlers(
    bowler_stats: pd.DataFrame,
    weights: Optional[Dict[str, float]] = None,
) -> pd.DataFrame:
    """Score and rank all 10 shortlisted bowlers; keep 0-delivery players unranked at bottom."""
    rows = []
    for _, r in bowler_stats.iterrows():
        rd = r.to_dict()
        score, bd = calculate_bowler_reliability(rd, weights=weights)
        narr = _bowler_narrative(rd, bd)
        rd["reliability_score"] = score
        rd["raw_reliability_score"] = bd["raw_score"]
        rd["sample_credibility"] = bd["credibility"]
        rd["reliability_status"] = bd["status"]
        rd["is_provisional"] = bd["is_provisional"]
        rd["sample_warning"] = bd["sample_warning"]
        rd["score_components"] = bd["components"]
        rd.update(narr)
        bio = EXTERNAL_BIO.get(rd["player_name"], {})
        rd["nationality"] = bio.get("nationality", "Not available in supplied dataset.")
        rd["primary_role"] = bio.get("primary_role", "Bowler")
        rd["batting_style_bio"] = bio.get("batting_style", "Not available in supplied dataset.")
        rd["bowling_style_bio"] = bio.get("bowling_style", "Not available in supplied dataset.")
        rows.append(rd)

    df = pd.DataFrame(rows)
    df["_sort_has"] = df["reliability_score"].notna().astype(int)
    df["_sort_score"] = df["reliability_score"].fillna(-1.0)
    df["_sort_balls"] = df["pressure_balls"].fillna(0)
    df = df.sort_values(
        by=["_sort_has", "_sort_score", "_sort_balls"],
        ascending=[False, False, False],
    ).reset_index(drop=True)

    ranks = []
    r_counter = 1
    for _, row in df.iterrows():
        if pd.notna(row["reliability_score"]):
            ranks.append(r_counter)
            r_counter += 1
        else:
            ranks.append(None)
    df["rank"] = ranks
    df.drop(columns=["_sort_has", "_sort_score", "_sort_balls"], inplace=True)
    return df


def explain_ranking_pair(higher_row: Dict[str, Any], lower_row: Dict[str, Any], role: str = "Batter") -> str:
    """Explain concretely why player A ranks above player B based on component scores and sample size."""
    a_name = higher_row["player_name"]
    b_name = lower_row["player_name"]
    a_sc = higher_row.get("reliability_score")
    b_sc = lower_row.get("reliability_score")

    if a_sc is None:
        return f"Insufficient data to compare {a_name} and {b_name}."
    if b_sc is None:
        return (
            f"{a_name} ranks ahead of {b_name} because {a_name} has empirical pressure evidence "
            f"(Score {a_sc:.1f}, {int(higher_row.get('pressure_balls', 0))} pressure balls), whereas "
            f"{b_name} has insufficient ball-by-ball data in the supplied dataset."
        )

    a_comp = higher_row.get("score_components") or {}
    b_comp = lower_row.get("score_components") or {}

    diffs = []
    labels = {
        "pressure_sr": "Pressure SR",
        "pressure_avg": "Pressure Avg",
        "pressure_dot_control": "Dot-Ball Control",
        "pressure_boundary": "Boundary Production",
        "pressure_economy": "Pressure Economy",
        "pressure_wickets": "Pressure Wickets",
        "pressure_dot_pct": "Pressure Dot%",
        "boundary_prevention": "Boundary Prevention",
        "consistency": "Consistency",
        "sample_size": "Sample Reliability",
    }
    for k, av in a_comp.items():
        bv = b_comp.get(k)
        if av is not None and bv is not None:
            diffs.append((av - bv, labels.get(k, k), av, bv))
    diffs.sort(key=lambda x: x[0], reverse=True)

    top_edges = [f"{lbl} ({av:.1f} vs {bv:.1f})" for d, lbl, av, bv in diffs[:2] if d > 0]
    edge_str = ", ".join(top_edges) if top_edges else "stronger sample credibility"

    return (
        f"{a_name} ({a_sc:.1f}) ranks above {b_name} ({b_sc:.1f}) by {a_sc - b_sc:+.1f} pts, "
        f"driven primarily by advantages in {edge_str} "
        f"(sample credibility: {higher_row.get('sample_credibility', 0):.2f} vs "
        f"{lower_row.get('sample_credibility', 0):.2f})."
    )


def sensitivity_analysis(
    stats_df: pd.DataFrame,
    role: str = "Batter",
) -> pd.DataFrame:
    """
    Test ranking stability across 5 distinct weight profiles to verify that top
    selections are not fragile artifacts of a single weight choice.
    """
    if role == "Batter":
        scenarios = {
            "Default (Balanced)": DEFAULT_BATTER_WEIGHTS,
            "Impact-Heavy (SR+Bnd)": {
                "pressure_sr": 0.35,
                "pressure_avg": 0.15,
                "pressure_dot_control": 0.10,
                "pressure_boundary": 0.25,
                "consistency": 0.10,
                "sample_size": 0.05,
            },
            "Anchor-Heavy (Avg+Dot)": {
                "pressure_sr": 0.15,
                "pressure_avg": 0.30,
                "pressure_dot_control": 0.25,
                "pressure_boundary": 0.10,
                "consistency": 0.15,
                "sample_size": 0.05,
            },
            "Consistency-Heavy": {
                "pressure_sr": 0.20,
                "pressure_avg": 0.15,
                "pressure_dot_control": 0.15,
                "pressure_boundary": 0.10,
                "consistency": 0.30,
                "sample_size": 0.10,
            },
            "Sample-Conservative": {
                "pressure_sr": 0.20,
                "pressure_avg": 0.15,
                "pressure_dot_control": 0.15,
                "pressure_boundary": 0.15,
                "consistency": 0.15,
                "sample_size": 0.20,
            },
        }
        rank_fn = rank_batters
    else:
        scenarios = {
            "Default (Balanced)": DEFAULT_BOWLER_WEIGHTS,
            "Economy-Heavy": {
                "pressure_economy": 0.35,
                "pressure_wickets": 0.15,
                "pressure_dot_pct": 0.20,
                "boundary_prevention": 0.15,
                "consistency": 0.10,
                "sample_size": 0.05,
            },
            "Wicket-Taker Heavy": {
                "pressure_economy": 0.15,
                "pressure_wickets": 0.35,
                "pressure_dot_pct": 0.15,
                "boundary_prevention": 0.15,
                "consistency": 0.15,
                "sample_size": 0.05,
            },
            "Consistency-Heavy": {
                "pressure_economy": 0.20,
                "pressure_wickets": 0.15,
                "pressure_dot_pct": 0.15,
                "boundary_prevention": 0.10,
                "consistency": 0.30,
                "sample_size": 0.10,
            },
            "Sample-Conservative": {
                "pressure_economy": 0.20,
                "pressure_wickets": 0.15,
                "pressure_dot_pct": 0.15,
                "boundary_prevention": 0.15,
                "consistency": 0.15,
                "sample_size": 0.20,
            },
        }
        rank_fn = rank_bowlers

    player_ranks: Dict[str, Dict[str, Any]] = {}
    for scen_name, w in scenarios.items():
        ranked = rank_fn(stats_df, weights=w)
        for _, r in ranked.iterrows():
            pname = r["player_name"]
            if pname not in player_ranks:
                player_ranks[pname] = {"player_name": pname}
            player_ranks[pname][f"{scen_name} Rank"] = int(r["rank"]) if pd.notna(r["rank"]) else None
            player_ranks[pname][f"{scen_name} Score"] = (
                round(float(r["reliability_score"]), 1) if pd.notna(r["reliability_score"]) else None
            )

    res = pd.DataFrame(list(player_ranks.values()))
    rank_cols = [c for c in res.columns if c.endswith(" Rank")]
    res["Min Rank"] = res[rank_cols].min(axis=1)
    res["Max Rank"] = res[rank_cols].max(axis=1)
    res["Rank Spread"] = res["Max Rank"] - res["Min Rank"]
    default_col = "Default (Balanced) Rank"
    res = res.sort_values(by=[default_col], na_position="last").reset_index(drop=True)
    return res
