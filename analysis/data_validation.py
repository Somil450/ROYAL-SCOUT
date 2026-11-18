"""
analysis/data_validation.py
Data quality audit, safe player ID resolution (never merging homonymous players),
and per-player data coverage verification for the 20-player fixed shortlist.
"""
import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd

from analysis.constants import (
    ALL_PLAYERS,
    BATTERS,
    BOWLERS,
    NAME_ALIASES,
)
from analysis.data_cleaning import DEFAULT_DATA_DIR


def _normalize_name(name: str) -> str:
    """Normalize punctuation/spacing for safe alias matching without conflating distinct people."""
    if not isinstance(name, str):
        return ""
    s = name.lower().replace(".", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def find_player_matches(
    name: str,
    ctpm: pd.DataFrame,
    bbb: Optional[pd.DataFrame] = None,
) -> List[Tuple[int, str]]:
    """Return candidate (player_id, player_name) pairs matching name."""
    lookup_frames = [ctpm[["player_id", "player_name"]].dropna().drop_duplicates()]
    if bbb is not None:
        if {"striker_id", "striker_name"}.issubset(bbb.columns):
            lookup_frames.append(
                bbb[["striker_id", "striker_name"]]
                .rename(columns={"striker_id": "player_id", "striker_name": "player_name"})
                .dropna()
                .drop_duplicates()
            )
        if {"bowler_id", "bowler_name"}.issubset(bbb.columns):
            lookup_frames.append(
                bbb[["bowler_id", "bowler_name"]]
                .rename(columns={"bowler_id": "player_id", "bowler_name": "player_name"})
                .dropna()
                .drop_duplicates()
            )

    players = pd.concat(lookup_frames, ignore_index=True).drop_duplicates(subset=["player_id", "player_name"])
    players["player_id"] = players["player_id"].astype(int)
    players["_norm"] = players["player_name"].apply(_normalize_name)

    alias_target = NAME_ALIASES.get(name, name)
    norm_target = _normalize_name(alias_target)

    # 1. Exact normalized match
    exact = players[players["_norm"] == norm_target]
    if len(exact) > 0:
        return [(int(r.player_id), str(r.player_name)) for r in exact.itertuples()]

    # 2. Exact match on original name normalized
    norm_orig = _normalize_name(name)
    exact_orig = players[players["_norm"] == norm_orig]
    if len(exact_orig) > 0:
        return [(int(r.player_id), str(r.player_name)) for r in exact_orig.itertuples()]

    # 3. Token-subset fallback (only return candidates for inspection; never auto-merge)
    tokens = [t for t in norm_orig.split() if len(t) > 1]
    if tokens:
        mask = players["_norm"].apply(lambda x: all(tok in x.split() for tok in tokens))
        sub = players[mask]
        if len(sub) > 0:
            return [(int(r.player_id), str(r.player_name)) for r in sub.itertuples()]

    return []


def resolve_player_id(
    name: str,
    ctpm: pd.DataFrame,
    bbb: Optional[pd.DataFrame] = None,
) -> Optional[int]:
    """
    Resolve shortlist player name to a single verified player_id.
    Returns None if no unambiguous match exists (never merges distinct players).
    """
    candidates = find_player_matches(name, ctpm, bbb)
    unique_ids = sorted({pid for pid, _ in candidates})
    if len(unique_ids) == 1:
        return unique_ids[0]
    return None


def build_shortlist_registry(data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    Resolve all 20 fixed shortlist players to their verified player_id,
    dataset name, teams, competitions, squad appearances, matches played,
    and ball-by-ball coverage.
    """
    ctpm = data["ctpm"]
    p11 = data["playing_eleven"]
    bbb = data["ball_by_ball"]
    matches = data["matches"]
    comps = data["competitions"]

    ctpm_full = ctpm.merge(comps[["comp_id", "match_format", "season"]], on="comp_id", how="left")
    bbb_match_ids = set(bbb["match_id"].unique())

    records: List[Dict[str, Any]] = []
    for role, plist in [("Batter", BATTERS), ("Bowler", BOWLERS)]:
        for display_name in plist:
            pid = resolve_player_id(display_name, ctpm, bbb)
            if pid is None:
                records.append(
                    {
                        "player_name": display_name,
                        "dataset_name": None,
                        "player_id": None,
                        "role_group": role,
                        "teams": [],
                        "competitions": [],
                        "seasons": [],
                        "squad_entries": 0,
                        "matches_in_p11_played": 0,
                        "matches_in_bbb": 0,
                        "striker_deliveries": 0,
                        "bowler_deliveries": 0,
                        "coverage_status": "Unmatched",
                    }
                )
                continue

            c_rows = ctpm_full[ctpm_full["player_id"] == pid]
            p_rows = p11[p11["player_id"] == pid]
            p_played = p_rows[p_rows["is_played"] == True]  # noqa: E712

            ds_names = c_rows["player_name"].dropna().unique().tolist()
            ds_name = ds_names[0] if ds_names else display_name

            s_rows = bbb[bbb["striker_id"] == pid]
            b_rows = bbb[bbb["bowler_id"] == pid]

            played_match_ids = set(p_played["match_id"].unique())
            bbb_appear_ids = set(s_rows["match_id"].unique()) | set(b_rows["match_id"].unique())
            all_played_in_bbb = (played_match_ids & bbb_match_ids) | bbb_appear_ids

            primary_delivs = len(s_rows) if role == "Batter" else len(b_rows)
            if primary_delivs == 0:
                status = "Insufficient Data (0 deliveries)"
            elif primary_delivs < 60:
                status = "Low Sample (Provisional)"
            else:
                status = "Verified Coverage"

            records.append(
                {
                    "player_name": display_name,
                    "dataset_name": ds_name,
                    "player_id": int(pid),
                    "role_group": role,
                    "teams": sorted(c_rows["team_name"].dropna().unique().tolist()),
                    "competitions": sorted(c_rows["comp_name"].dropna().unique().tolist()),
                    "seasons": sorted(c_rows["season"].dropna().astype(str).unique().tolist()),
                    "squad_entries": int(len(p_rows)),
                    "matches_in_p11_played": int(len(played_match_ids)),
                    "matches_in_bbb": int(len(all_played_in_bbb)),
                    "striker_deliveries": int(len(s_rows)),
                    "bowler_deliveries": int(len(b_rows)),
                    "coverage_status": status,
                }
            )

    return pd.DataFrame(records)


def generate_data_audit(
    data: Dict[str, pd.DataFrame],
    save_path: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Generate a complete, empirically verified data audit from the six CSVs.
    Every count is derived directly from the files (zero hardcoded numbers).
    """
    bbb = data["ball_by_ball"]
    matches = data["matches"]
    p11 = data["playing_eleven"]
    ctpm = data["ctpm"]
    teams = data["teams"]
    comps = data["competitions"]

    # Date range
    dates = pd.to_datetime(matches["match_date"], errors="coerce").dropna()
    earliest_date = dates.min().strftime("%Y-%m-%d") if len(dates) else None
    latest_date = dates.max().strftime("%Y-%m-%d") if len(dates) else None

    # Missing ball-by-ball matches
    match_ids_all = set(matches["match_id"].dropna().unique())
    match_ids_bbb = set(bbb["match_id"].dropna().unique())
    missing_bbb_ids = sorted(int(m) for m in (match_ids_all - match_ids_bbb))
    extra_bbb_ids = sorted(int(m) for m in (match_ids_bbb - match_ids_all))

    missing_bbb_details = (
        matches[matches["match_id"].isin(missing_bbb_ids)][
            ["match_id", "match_date", "home_team", "away_team", "result"]
        ]
        .fillna("Unknown")
        .to_dict(orient="records")
    )

    # Duplicate checks
    duplicates = {
        "ball_by_ball_exact_rows": int(bbb.duplicated().sum()),
        "ball_by_ball_delivery_key": int(
            bbb.duplicated(subset=["match_id", "innings", "overid", "over_ball_num"]).sum()
        ),
        "matches_exact_rows": int(matches.duplicated().sum()),
        "matches_match_id": int(matches["match_id"].duplicated().sum()),
        "playing_eleven_exact_rows": int(p11.duplicated().sum()),
        "ctpm_exact_rows": int(ctpm.duplicated().sum()),
        "teams_exact_rows": int(teams.duplicated().sum()),
        "competitions_exact_rows": int(comps.duplicated().sum()),
    }

    # Missing value counts (key columns)
    missing_records = {
        "ball_by_ball_null_striker_id": int(bbb["striker_id"].isna().sum()),
        "ball_by_ball_null_bowler_id": int(bbb["bowler_id"].isna().sum()),
        "ball_by_ball_null_runs": int(bbb["runs"].isna().sum()),
        "matches_null_result": int(matches["result"].isna().sum()),
        "matches_null_win_team_id": int(matches["win_team_id"].isna().sum()),
        "matches_dls_revised_target": int(matches["revised_target"].notna().sum()),
        "matches_dls_revised_overs": int(matches["second_inn_revised_overs"].notna().sum()),
    }

    # Homonymous player name detection (same player_name, different player_id)
    name_to_ids = ctpm.groupby("player_name")["player_id"].nunique()
    homonymous_names = sorted(name_to_ids[name_to_ids > 1].index.tolist())

    # Unmatched IDs across relational tables
    ctpm_pids = set(ctpm["player_id"].dropna().unique())
    unmatched_ids = {
        "p11_ids_not_in_ctpm": int(len(set(p11["player_id"].dropna().unique()) - ctpm_pids)),
        "bbb_striker_ids_not_in_ctpm": int(len(set(bbb["striker_id"].dropna().unique()) - ctpm_pids)),
        "bbb_bowler_ids_not_in_ctpm": int(len(set(bbb["bowler_id"].dropna().unique()) - ctpm_pids)),
    }

    # Extras & dismissals audit
    extras_breakdown = {
        ("Normal (None)" if pd.isna(k) else str(k)): int(v)
        for k, v in bbb["extras_type"].value_counts(dropna=False).items()
    }
    dismissals_breakdown = {
        str(k): int(v)
        for k, v in bbb["dismissal_type"].dropna().value_counts().items()
    }

    # Format breakdown
    format_breakdown = {
        str(k): int(v)
        for k, v in comps["match_format"].value_counts(dropna=False).items()
    }
    ipl_comps = comps[comps["comp_name"].astype(str).str.contains("IPL", case=False, na=False)]

    # Shortlist coverage
    registry = build_shortlist_registry(data)
    shortlist_coverage = registry.to_dict(orient="records")

    audit = {
        "total_matches_metadata": int(matches["match_id"].nunique()),
        "total_matches_with_bbb": int(bbb["match_id"].nunique()),
        "missing_bbb_matches_count": len(missing_bbb_ids),
        "missing_bbb_match_ids": missing_bbb_ids,
        "missing_bbb_details": missing_bbb_details,
        "extra_bbb_matches_count": len(extra_bbb_ids),
        "total_deliveries": int(len(bbb)),
        "total_competitions": int(comps["comp_id"].nunique()),
        "ipl_competitions_count": int(len(ipl_comps)),
        "format_breakdown": format_breakdown,
        "total_teams": int(teams["team_id"].nunique()),
        "total_players": int(ctpm["player_id"].nunique()),
        "total_p11_rows": int(len(p11)),
        "total_p11_played_rows": int((p11["is_played"] == True).sum()),  # noqa: E712
        "earliest_date": earliest_date,
        "latest_date": latest_date,
        "super_over_deliveries": int((bbb["innings"] >= 3).sum()),
        "duplicates": duplicates,
        "missing_records": missing_records,
        "homonymous_player_names_count": len(homonymous_names),
        "homonymous_player_names": homonymous_names,
        "unmatched_player_ids": unmatched_ids,
        "extras_breakdown": extras_breakdown,
        "dismissals_breakdown": dismissals_breakdown,
        "shortlist_total": len(ALL_PLAYERS),
        "shortlist_batters_with_data": int(
            registry[(registry["role_group"] == "Batter") & (registry["striker_deliveries"] > 0)].shape[0]
        ),
        "shortlist_bowlers_with_data": int(
            registry[(registry["role_group"] == "Bowler") & (registry["bowler_deliveries"] > 0)].shape[0]
        ),
        "shortlist_coverage": shortlist_coverage,
    }

    if save_path is None:
        save_path = os.path.join(DEFAULT_DATA_DIR, "data_audit.json")
    try:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        with open(save_path, "w", encoding="utf-8") as f:
            json.dump(audit, f, indent=2, default=str)
    except OSError:
        pass

    return audit
