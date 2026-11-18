"""
analysis/constants.py
Fixed competition shortlist, verified player ID alias mappings, configurable
pressure thresholds, reliability weights, and strictly separated external
biographical metadata (never mixed with dataset-derived statistics).
"""
from dataclasses import dataclass, asdict
from typing import Dict, List

# Fixed 20-player shortlist — DO NOT alter, replace, or remove players.
BATTERS: List[str] = [
    "Shimron Hetmyer",
    "Matthew Breetzke",
    "Bevon Jacobs",
    "Anmolpreet Singh",
    "Nehal Wadhera",
    "Nitish Rana",
    "Abishek Porel",
    "Kamindu Mendis",
    "Karun Nair",
    "Danish Malewar",
]

BOWLERS: List[str] = [
    "Nahid Rana",
    "Wanindu Hasaranga",
    "Sonny Baker",
    "Mahli Beardman",
    "Deepak Chahar",
    "Mayank Markande",
    "Chama Milind",
    "Shivam Shukla",
    "Akash Deep",
    "Naman Tiwari",
]

ALL_PLAYERS: List[str] = BATTERS + BOWLERS

# Verified alias mapping between shortlist display name and exact dataset player_name
NAME_ALIASES: Dict[str, str] = {
    "M. Shahrukh Khan": "M Shahrukh Khan",
}

# Verified cricket delivery constants (audited directly against ball_by_ball.csv)
ILLEGAL_EXTRAS_TYPES = {"wide", "Overstep", "other"}  # Re-bowled deliveries (wides + no-balls)
NO_BALL_EXTRAS_TYPES = {"Overstep", "other"}          # Overstep & waist-high/other no-balls
WIDE_EXTRAS_TYPES = {"wide"}
NON_BOWLER_EXTRAS_TYPES = {"byes", "legbyes", "Penalty"}
BOWLER_WICKET_DISMISSALS = {"Caught", "Bowled", "LBW", "Stump", "Hit Wicket"}
NON_BOWLER_WICKET_DISMISSALS = {
    "RunOut",
    "Retire Out",
    "Obstracting the field",
    "Obstructing the field",
}


@dataclass
class PressureConfig:
    """Configurable match-context pressure thresholds."""
    # Innings 2 (Chasing) — High Pressure thresholds
    chase_high_rrr: float = 10.0
    chase_high_max_balls_rem: int = 48        # Last 8 overs when RRR >= 10
    chase_extreme_rrr: float = 12.0           # Extreme RRR anytime after over 3
    chase_crunch_balls_rem: int = 18          # Final 3 overs with RRR >= 8 & >=10 needed
    chase_crunch_rrr: float = 8.0
    chase_collapse_wkts_rem: int = 5          # <=5 wickets in hand & RRR >= 8.5
    chase_collapse_rrr: float = 8.5
    chase_tail_wkts_rem: int = 3              # <=3 wickets in hand & RRR >= 6.0
    chase_tail_rrr: float = 6.0
    chase_min_runs_high: int = 10             # Avoid classifying 5 off 30 as pressure

    # Innings 2 (Chasing) — Moderate Pressure thresholds
    chase_mod_rrr: float = 8.0
    chase_mod_max_balls_rem: int = 78
    chase_mod_wkts_rem: int = 6
    chase_mod_wkts_rrr: float = 7.0
    chase_mod_late_balls_rem: int = 24
    chase_mod_late_rrr: float = 6.0
    chase_min_runs_mod: int = 8

    # Innings 1 (Setting a Target) — High & Moderate Pressure thresholds
    inn1_pp_collapse_wkts: int = 3            # >=3 down in Powerplay (overs 1-6)
    inn1_mid_collapse_wkts: int = 4           # >=4 down by over 10
    inn1_late_collapse_wkts: int = 5          # >=5 down by over 15
    inn1_death_start_over: int = 17           # Overs 17-20 high-leverage death overs
    inn1_death_low_crr: float = 8.0           # Under-par scoring rate entering death
    inn1_death_launch_crr: float = 8.5        # High scoring rate launching against bowlers

    def to_dict(self) -> Dict:
        return asdict(self)


DEFAULT_BATTER_WEIGHTS: Dict[str, float] = {
    "pressure_sr": 0.25,
    "pressure_avg": 0.20,
    "pressure_dot_control": 0.15,
    "pressure_boundary": 0.15,
    "consistency": 0.15,
    "sample_size": 0.10,
}

DEFAULT_BOWLER_WEIGHTS: Dict[str, float] = {
    "pressure_economy": 0.25,
    "pressure_wickets": 0.20,
    "pressure_dot_pct": 0.15,
    "boundary_prevention": 0.15,
    "consistency": 0.15,
    "sample_size": 0.10,
}

# Sample-size reliability thresholds
BATTER_MIN_RELIABLE_PRESSURE_BALLS = 60
BATTER_LOW_SAMPLE_PRESSURE_BALLS = 30
BATTER_PRIOR_BALLS = 55.0

BOWLER_MIN_RELIABLE_PRESSURE_BALLS = 60
BOWLER_LOW_SAMPLE_PRESSURE_BALLS = 30
BOWLER_PRIOR_BALLS = 60.0

# External biographical reference (clearly separated from dataset-derived metrics)
# Batting/bowling styles cross-checked against dataset columns where present.
EXTERNAL_BIO: Dict[str, Dict[str, str]] = {
    "Shimron Hetmyer": {
        "nationality": "West Indies",
        "primary_role": "Middle-Order Finisher",
        "batting_style": "Left-hand bat",
        "bowling_style": "Right-arm offbreak",
    },
    "Matthew Breetzke": {
        "nationality": "South Africa",
        "primary_role": "Top-Order Batter / WK",
        "batting_style": "Right-hand bat",
        "bowling_style": "Not applicable",
    },
    "Bevon Jacobs": {
        "nationality": "New Zealand",
        "primary_role": "Middle-Order Finisher",
        "batting_style": "Right-hand bat",
        "bowling_style": "Not applicable",
    },
    "Anmolpreet Singh": {
        "nationality": "India",
        "primary_role": "Top-Order Batter",
        "batting_style": "Right-hand bat",
        "bowling_style": "Right-arm offbreak",
    },
    "Nehal Wadhera": {
        "nationality": "India",
        "primary_role": "Middle-Order Batter",
        "batting_style": "Left-hand bat",
        "bowling_style": "Right-arm legbreak",
    },
    "Nitish Rana": {
        "nationality": "India",
        "primary_role": "Middle-Order Batter",
        "batting_style": "Left-hand bat",
        "bowling_style": "Right-arm offbreak",
    },
    "Abishek Porel": {
        "nationality": "India",
        "primary_role": "Wicketkeeper-Batter",
        "batting_style": "Left-hand bat",
        "bowling_style": "Not applicable",
    },
    "Kamindu Mendis": {
        "nationality": "Sri Lanka",
        "primary_role": "Batting All-Rounder (Ambidextrous Spin)",
        "batting_style": "Left-hand bat",
        "bowling_style": "Ambidextrous (RA Offbreak & SLA Orthodox)",
    },
    "Karun Nair": {
        "nationality": "India",
        "primary_role": "Top/Middle-Order Batter",
        "batting_style": "Right-hand bat",
        "bowling_style": "Right-arm offbreak",
    },
    "Danish Malewar": {
        "nationality": "India",
        "primary_role": "Top-Order Batter",
        "batting_style": "Right-hand bat",
        "bowling_style": "Right-arm legbreak",
    },
    "Nahid Rana": {
        "nationality": "Bangladesh",
        "primary_role": "Express Fast Bowler",
        "batting_style": "Right-hand bat",
        "bowling_style": "Right-arm fast",
    },
    "Wanindu Hasaranga": {
        "nationality": "Sri Lanka",
        "primary_role": "Wrist-Spin All-Rounder",
        "batting_style": "Right-hand bat",
        "bowling_style": "Right-arm legbreak",
    },
    "Sonny Baker": {
        "nationality": "England",
        "primary_role": "Fast Bowler",
        "batting_style": "Right-hand bat",
        "bowling_style": "Right-arm fast-medium",
    },
    "Mahli Beardman": {
        "nationality": "Australia",
        "primary_role": "Fast Bowler",
        "batting_style": "Right-hand bat",
        "bowling_style": "Right-arm fast",
    },
    "Deepak Chahar": {
        "nationality": "India",
        "primary_role": "Swing / Powerplay Bowler",
        "batting_style": "Right-hand bat",
        "bowling_style": "Right-arm medium-fast",
    },
    "Mayank Markande": {
        "nationality": "India",
        "primary_role": "Leg-Spin Bowler",
        "batting_style": "Right-hand bat",
        "bowling_style": "Right-arm legbreak",
    },
    "Chama Milind": {
        "nationality": "India",
        "primary_role": "Left-Arm Seam Bowler",
        "batting_style": "Left-hand bat",
        "bowling_style": "Left-arm medium-fast",
    },
    "Shivam Shukla": {
        "nationality": "India",
        "primary_role": "Mystery / Wrist-Spin Bowler",
        "batting_style": "Right-hand bat",
        "bowling_style": "Right-arm legbreak",
    },
    "Akash Deep": {
        "nationality": "India",
        "primary_role": "Seam Bowler",
        "batting_style": "Right-hand bat",
        "bowling_style": "Right-arm fast-medium",
    },
    "Naman Tiwari": {
        "nationality": "India",
        "primary_role": "Left-Arm Pace Bowler",
        "batting_style": "Right-hand bat",
        "bowling_style": "Left-arm fast-medium",
    },
}

# Rajasthan Royals inspired palette
COLORS = {
    "primary_navy": "#101A36",
    "secondary_navy": "#1B294B",
    "pink": "#F27AA8",
    "royal_blue": "#4265C5",
    "white": "#FFFFFF",
    "muted": "#AEBBD5",
    "border": "#35415D",
    "success": "#27AE60",
    "warning": "#F39C12",
    "danger": "#E74C3C",
}
