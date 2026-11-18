# ROYAL SCOUT — IPL 2027 Pressure Performance Intelligence Platform

An evidence-driven, interactive cricket analytics and player scouting platform designed to evaluate a fixed 20-player IPL 2027 shortlist (**10 Batters** and **10 Bowlers**) under genuine match-context pressure across historical IPL and T20 International ball-by-ball records (2022–2026).

> **Disclaimer:** Independent competition analytics platform inspired by Rajasthan Royals' visual identity. Not an official Rajasthan Royals product.

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Launch the Interactive 7-Page Dashboard
```bash
streamlit run app.py
```

### 3. Run Automated Tests & Raw-CSV Reconciliation
```bash
python -m pytest tests/ -v
```

### 4. Generate the Scouting PDF Report & CSV Leaderboards
```bash
python reports/generate_report.py
```

## Project Architecture

```text
RR_Challenge/
├── app.py                              # Main Streamlit entry point & platform overview
├── ui_components.py                    # Shared RR dark design system, filters, avatars & Plotly theme
├── requirements.txt                    # Python dependencies
├── .gitignore                          # Excludes proprietary raw competition CSVs
├── data/                               # Local proprietary CSVs (gitignored) + data_audit.json
├── analysis/
│   ├── constants.py                    # Fixed 20-player shortlist, thresholds, weights & external bio
│   ├── data_cleaning.py                # Legal delivery, extras, bowler runs & wicket attribution
│   ├── data_validation.py              # Empirical audit, safe player_id resolution & coverage registry
│   ├── pressure_model.py               # Vectorized pre-delivery match-context Pressure Engine
│   ├── batting_metrics.py              # Overall, phase, position, chase & pressure batting metrics
│   ├── bowling_metrics.py              # Overall, phase, defending & pressure bowling metrics
│   ├── reliability_model.py            # 0–100 Reliability Index with Empirical Bayes shrinkage
│   ├── ranking_model.py                # Top-10 rankings, explainability & 5-scenario sensitivity
│   └── pipeline.py                     # Unified orchestration & filter pipeline
├── pages/
│   ├── 1_Command_Centre.py             # Executive KPIs, overview charts & shortlist coverage
│   ├── 2_Batter_Intelligence.py        # 10-batter leaderboard, phase/chase splits & player dossiers
│   ├── 3_Bowler_Intelligence.py        # 10-bowler leaderboard, death/phase splits & spell dossiers
│   ├── 4_Pressure_Lab.py               # Quadrant scatters, RRR × Wickets heatmaps & over trends
│   ├── 5_Player_Comparison.py          # 2- or 3-player radar charts, raw comparisons & verdicts
│   ├── 6_Scouting_Board.py             # Ranked Top 10 Batters & Bowlers with live weight sliders
│   └── 7_Methodology.py                # Full data audit, formulas, shrinkage curve & sensitivity
├── assets/
│   ├── logo.png                        # Custom ROYAL SCOUT emblem
│   ├── logo.py                         # Inline SVG branding helper
│   ├── fetch_player_images.py          # Verified Wikimedia Commons portrait fetcher
│   ├── image_sources.json              # Verified portrait URLs, licenses & credits
│   └── player_images/                  # Cached verified 320×320 player portraits
├── reports/
│   ├── generate_report.py              # ReportLab PDF + CSV export generator
│   └── generated_reports/              # Output PDF report & CSV leaderboards
└── tests/
    ├── test_data_cleaning.py           # Delivery legality, extras, wickets & ID resolution tests
    ├── test_cricket_metrics.py         # Hand-calculated formulas + 5-batter/5-bowler raw CSV audit
    ├── test_pressure_model.py          # Context-aware pressure rules & accumulation tests
    └── test_reliability_model.py       # Normalization, shrinkage & missing-data safety tests
```

## Data Security & No-Fabrication Policy
- Raw competition CSV files are processed strictly locally and excluded from version control via `.gitignore`.
- Every statistic is traceable to underlying ball-by-ball records; players with zero deliveries (`Chama Milind`, `Shivam Shukla`, `Naman Tiwari`) are transparently marked **Insufficient Data** rather than imputed.
