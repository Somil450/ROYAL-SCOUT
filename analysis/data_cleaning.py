"""
analysis/data_cleaning.py
Loads the six competition CSVs, performs cricket-accurate delivery cleaning,
extras & dismissal classification, legal ball calculation, and relational joins.

Documented transformations:
1. Legal delivery (`is_legal_delivery`): excludes wides ('wide') and no-balls
   ('Overstep', 'other'). Byes, leg-byes, and standard deliveries count as legal.
   The single 'Penalty' row (match 16753, inn 2, ov 6, ball 4) occupies a legal
   ball slot in the over sequence and is excluded from bowler runs conceded.
2. Batter ball faced (`is_batter_ball`): excludes 'wide' only. In cricket laws,
   no-balls, byes, and leg-byes all count as balls faced by the striker.
3. Bowler runs conceded (`bowler_runs_conceded`): batter `runs` plus `extras1_runs`
   ONLY when `extras_type` is 'wide', 'Overstep', or 'other'. Byes, leg-byes,
   penalty runs, and `extras_2_runs` (byes/leg-byes off no-balls) are excluded.
4. Team runs (`total_runs`): `runs + extras1_runs + extras_2_runs`.
5. Bowler-credited wickets (`is_bowler_wicket`): `is_wicket == True` AND
   `dismissal_type` in {'Caught', 'Bowled', 'LBW', 'Stump', 'Hit Wicket'}.
   Excludes RunOut, Retire Out, Obstructing/Obstracting the field.
6. Innings stage (`over_stage`): Powerplay (overs 1-6), Middle (7-15), Death (16-20).
"""
import os
import tarfile
from typing import Any, Dict, Optional
import numpy as np
import pandas as pd

from analysis.constants import (
    BOWLER_WICKET_DISMISSALS,
    ILLEGAL_EXTRAS_TYPES,
    NO_BALL_EXTRAS_TYPES,
    WIDE_EXTRAS_TYPES,
)

DEFAULT_DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"
)


def is_legal_delivery(extras_type: Any) -> bool:
    """Return True if a delivery counts as a legal ball bowled (not wide/no-ball)."""
    if pd.isna(extras_type) or extras_type is None or str(extras_type).strip() == "":
        return True
    et = str(extras_type).strip()
    if et.lower() in {"wide", "wides", "no ball", "noball", "no-ball", "overstep", "other"}:
        return False
    return et not in ILLEGAL_EXTRAS_TYPES


def is_batter_ball(extras_type: Any) -> bool:
    """Return True if a delivery counts as a ball faced by the striker (not wide)."""
    if pd.isna(extras_type) or extras_type is None or str(extras_type).strip() == "":
        return True
    et = str(extras_type).strip().lower()
    return et not in {"wide", "wides"}


def is_bowler_wicket(dismissal_type: Any, is_wicket_flag: bool = True) -> bool:
    """Return True if dismissal is credited to the bowler under cricket laws."""
    if not is_wicket_flag:
        return False
    if pd.isna(dismissal_type) or dismissal_type is None:
        return False
    dt = str(dismissal_type).strip()
    if dt in BOWLER_WICKET_DISMISSALS:
        return True
    # Case-insensitive fallback for unit tests / variants
    dt_low = dt.lower()
    return dt_low in {"caught", "bowled", "lbw", "stump", "stumped", "hit wicket", "caught and bowled"}


def bowler_runs_conceded(row: Dict[str, Any]) -> int:
    """
    Calculate runs charged to the bowler on a single delivery:
    batter runs + wide/no-ball penalty (extras1_runs).
    Excludes byes, legbyes, penalty runs, and extras_2_runs (byes off no-balls).
    """
    runs = int(row.get("runs", 0) or 0)
    et = row.get("extras_type", None)
    e1 = int(row.get("extras1_runs", 0) or 0)
    if pd.isna(et) or et is None:
        return runs
    et_str = str(et).strip()
    et_low = et_str.lower()
    if et_str in ILLEGAL_EXTRAS_TYPES or et_low in {"wide", "wides", "no ball", "noball", "no-ball", "overstep", "other"}:
        return runs + e1
    return runs


def classify_over_stage(over: Any) -> str:
    """Classify 1-indexed T20 over into Powerplay (1-6), Middle (7-15), or Death (16-20)."""
    try:
        ov = int(over)
    except (TypeError, ValueError):
        return "Unknown"
    if ov <= 6:
        return "Powerplay"
    if ov <= 15:
        return "Middle"
    return "Death"


def get_innings_stage(over: Any, ball: Optional[int] = None) -> str:
    """Alias for classify_over_stage returning canonical T20 innings phase."""
    return classify_over_stage(over)


def ensure_data_extracted(data_dir: str = DEFAULT_DATA_DIR) -> None:
    """
    If uncompressed CSVs are absent (e.g. fresh cloud container) but the bundled
    compressed archive `royal_scout_pack.tar.gz` is present, extract it safely.
    """
    bbb_path = os.path.join(data_dir, "ball_by_ball.csv")
    archive_path = os.path.join(data_dir, "royal_scout_pack.tar.gz")
    if os.path.exists(bbb_path) or not os.path.exists(archive_path):
        return
    with tarfile.open(archive_path, "r:gz") as tf:
        for member in tf.getmembers():
            if member.isfile() and member.name.endswith(".csv") and "/" not in member.name and "\\" not in member.name:
                src = tf.extractfile(member)
                if src is not None:
                    with open(os.path.join(data_dir, member.name), "wb") as dst:
                        dst.write(src.read())


def load_all_data(data_dir: str = DEFAULT_DATA_DIR) -> Dict[str, pd.DataFrame]:
    """Load all six competition CSV files from data_dir preserving raw provenance."""
    ensure_data_extracted(data_dir)
    file_map = {
        "ball_by_ball": "ball_by_ball.csv",
        "matches": "matches.csv",
        "playing_eleven": "playing_eleven.csv",
        "ctpm": "competition_team_player_mapping.csv",
        "teams": "teams.csv",
        "competitions": "competitions.csv",
    }
    loaded: Dict[str, pd.DataFrame] = {}
    for key, fname in file_map.items():
        path = os.path.join(data_dir, fname)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Required dataset file not found: {path}")
        loaded[key] = pd.read_csv(path, low_memory=False)
    return loaded


def clean_ball_by_ball(
    bbb: pd.DataFrame,
    matches: Optional[pd.DataFrame] = None,
    competitions: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """
    Clean and enrich ball-by-ball DataFrame with vectorized cricket flags,
    deterministic delivery ordering, and relational match/competition metadata.
    """
    df = bbb.copy()

    # Drop exact duplicate rows if any exist
    df = df.drop_duplicates().reset_index(drop=True)

    # Normalize string whitespace on key categorical fields
    for col in ["striker_name", "non_striker_name", "bowler_name", "extras_type", "dismissal_type"]:
        if col in df.columns:
            mask = df[col].notna()
            df.loc[mask, col] = df.loc[mask, col].astype(str).str.strip()

    # Numeric coercion for core run / ID columns
    for col in ["runs", "extras1_runs", "extras_2_runs"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
        else:
            df[col] = 0

    for col in ["is_four", "is_six", "is_wicket"]:
        if col in df.columns:
            df[col] = df[col].fillna(False).astype(bool)
        else:
            df[col] = False

    # Vectorized delivery flags
    et_clean = df["extras_type"].fillna("").astype(str).str.strip()
    et_low = et_clean.str.lower()

    is_wide = et_low.isin({"wide", "wides"})
    is_noball = et_clean.isin(NO_BALL_EXTRAS_TYPES) | et_low.isin({"no ball", "noball", "no-ball", "overstep", "other"})
    is_illegal = is_wide | is_noball

    df["is_wide"] = is_wide
    df["is_noball"] = is_noball
    df["is_legal_delivery"] = ~is_illegal
    df["is_batter_ball"] = ~is_wide

    # Runs attribution
    df["total_runs"] = df["runs"] + df["extras1_runs"] + df["extras_2_runs"]
    df["bowler_runs_conceded"] = df["runs"] + np.where(is_illegal, df["extras1_runs"], 0)

    # Boundaries (verify against bat runs as well as explicit flags)
    df["is_boundary"] = df["is_four"] | df["is_six"]
    df["is_batter_dot"] = df["is_batter_ball"] & (df["runs"] == 0)
    df["is_bowler_dot"] = df["is_legal_delivery"] & (df["bowler_runs_conceded"] == 0)

    # Wicket attribution
    dt_clean = df["dismissal_type"].fillna("").astype(str).str.strip()
    dt_low = dt_clean.str.lower()
    df["is_bowler_wicket"] = df["is_wicket"] & (
        dt_clean.isin(BOWLER_WICKET_DISMISSALS)
        | dt_low.isin({"caught", "bowled", "lbw", "stump", "stumped", "hit wicket", "caught and bowled"})
    )

    # Innings phase classification (1-indexed overid)
    df["over_stage"] = np.where(
        df["overid"] <= 6,
        "Powerplay",
        np.where(df["overid"] <= 15, "Middle", "Death"),
    )

    # Flag super overs (innings 3 & 4)
    df["is_super_over"] = df["innings"] >= 3

    # Relational join to matches & competitions
    if matches is not None:
        m_cols = [
            c
            for c in [
                "match_id",
                "comp_id",
                "match_date",
                "stage",
                "venue_country",
                "home_team_id",
                "home_team",
                "away_team_id",
                "away_team",
                "first_inn_revised_overs",
                "second_inn_revised_overs",
                "revised_target",
                "knock_out",
                "win_team_id",
                "result",
            ]
            if c in matches.columns
        ]
        m_sub = matches[m_cols].drop_duplicates(subset=["match_id"])
        df = df.merge(m_sub, on="match_id", how="left")

        if competitions is not None and "comp_id" in df.columns:
            c_cols = [c for c in ["comp_id", "comp_name", "match_format", "season"] if c in competitions.columns]
            c_sub = competitions[c_cols].drop_duplicates(subset=["comp_id"])
            df = df.merge(c_sub, on="comp_id", how="left")

            # Clean normalized competition type: IPL vs T20I vs Other T20
            if "comp_name" in df.columns:
                df["comp_category"] = np.where(
                    df["comp_name"].astype(str).str.contains("IPL", case=False, na=False),
                    "IPL",
                    df.get("match_format", "T20I").fillna("T20I"),
                )

    # Parse match_date and extract year
    if "match_date" in df.columns:
        df["match_date_dt"] = pd.to_datetime(df["match_date"], errors="coerce")
        df["year"] = df["match_date_dt"].dt.year

    # Deterministic sort order
    sort_cols = [c for c in ["match_id", "innings", "overid", "over_ball_num", "innings_ball_num"] if c in df.columns]
    df = df.sort_values(sort_cols).reset_index(drop=True)

    return df
