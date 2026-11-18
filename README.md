<div align="center">

<img src="assets/logo.png" alt="ROYAL SCOUT — IPL 2027 Pressure Performance War Room" width="520" />

# ROYAL SCOUT · IPL 2027
### Pressure Performance Intelligence & All-Format Cricket Scouting War Room

[![Live Dashboard](https://img.shields.io/badge/LIVE_WAR_ROOM-Streamlit_Cloud-EA1A85?style=for-the-badge&logo=streamlit&logoColor=white)](https://somil450-royal-scout-app-qewp7f.streamlit.app/)
[![Deliveries Audited](https://img.shields.io/badge/Deliveries_Audited-200%2C999-254AA5?style=for-the-badge)](#empirical-dataset-audit)
[![Tests Passing](https://img.shields.io/badge/Pytest_%2B_UI_Checks-22%2F22_Passed-10B981?style=for-the-badge&logo=pytest&logoColor=white)](#verification--quality-assurance)
[![Cold Start](https://img.shields.io/badge/Cached_Cold_Start-0.60s-F5C542?style=for-the-badge)](#performance--architecture)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](requirements.txt)

**Live Interactive Platform:** [**https://somil450-royal-scout-app-qewp7f.streamlit.app/**](https://somil450-royal-scout-app-qewp7f.streamlit.app/)  
**Deliverables Included:** 7-Module Interactive Streamlit War Room · 14-Section Competition PDF Dossier · 1080p Narrated War-Room Journey Video · 22 Automated Unit & Raw-CSV Reconciliation Tests

> *Independent competition analytics platform inspired by Rajasthan Royals' Pink, Indigo & Gold identity (built for SupeRR Selector / IPL 2027 scouting). Not an official Rajasthan Royals product.*

</div>

---

## Executive Summary

**ROYAL SCOUT** solves T20 cricket's hardest recruitment problem: **separating genuine crunch-time match-winners from stat-padders and small-sample mirages.**

Across **200,999 audited real ball-by-ball deliveries** spanning **867 IPL and T20 International matches (2022–2026)**, ROYAL SCOUT evaluates a fixed **20-player IPL 2027 shortlist (10 Batters & 10 Bowlers)** using:

1. **Match-Context Pressure Engine:** Scores every single delivery on **pre-ball** Required Run Rate (RRR), runs/balls remaining, wickets in hand, DLS revised targets, and collapse state — rejecting simplistic "overs 16–20 = pressure" heuristics (*e.g., needing 5 off 30 balls is classified Normal; needing 50 off 18 is High Pressure*).
2. **Empirical Bayes Reliability Index (`0–100`):** Combines 6 weighted pressure metrics with shrinkage credibility $c = \frac{n}{n + k}$ toward a conservative prior (`38.0`), guaranteeing small-sample flukes cannot outrank proven high-volume performers.
3. **Real Ball-by-Ball Matchup Mining:** Extracts empirical **Pace vs. Spin** splits & dismissal modes for every batter, and **vs. RHB vs. LHB** economy/wicket splits for every bowler directly from `ball_by_ball.csv`.
4. **Strict Separation of Verified 2026 All-Format Career Records:** Pairs competition-pack pressure metrics with verified 2026 career records across **Overall T20, IPL, T20I, List A/ODI, and First-Class/Test** (CricTracker / ESPNcricinfo / ICC) so low-sample or 0-BBB domestic prospects are scouted honestly with **zero fabricated statistics**.
5. **Actionable Scouting Intelligence:** Every player card delivers concrete **Strong Points (Real Data)**, **Weak Points to Work On (Coaching Focus)**, and a tactical **Why We Choose** blueprint for Jaipur's Sawai Mansingh Stadium.

---

## Headline IPL 2027 Scouting Verdicts

| Core Tier | Top Picks | Why They Lead |
| :--- | :--- | :--- |
| **Batting Core** | **#1 Karun Nair (`64.1`)** · **#2 Shimron Hetmyer (`59.1`)** · **#3 Nitish Rana (`57.0`)** | Nair surges **+57.5 SR under pressure** (`176.1` Pres SR, Indian slot, 424 senior matches); Hetmyer carries the **#1 crunch volume (`935` pres balls, 83 inn)** with **`168.2` Death SR & `164.6` vs Pace**; Rana adds 127 IPL games & **`187.7` Death SR**. |
| **Middle-Order X-Factor** | **#6 Kamindu Mendis (`47.4`)** | **`165.8` Successful Chase SR**, historic **`59.60` FC / `53.66` Test Avg**, plus rare **ambidextrous spin** (bowling off-break to LHB & SLA orthodox to RHB; `30` T20 wkts @ `8.08` Econ). |
| **Bowling Core** | **#1 Wanindu Hasaranga (`67.2`)** · **#3 Mayank Markande (`52.7`)** · **#4 Deepak Chahar (`51.2`)** | Hasaranga dominates with **`79` pressure wickets**, **`7.64` Econ vs RHB**, and **`345` T20 wickets @ `7.02` Econ**; Markande (Indian leg-spin vs RHB) & Chahar (`101` IPL wkts, Powerplay swing) anchor the Indian bowling core. |
| **High-Upside Watch** | **#2 Sonny Baker (`59.8` Prov)** · **#5 Mahli Beardman (`47.1` Prov)** · **Chama Milind (0 BBB)** | Baker holds LHB to **`1.88` Econ** at 145+ km/h; Chama Milind is transparently flagged **0 BBB** in the dataset while showcasing **`121` T20 wickets @ `7.52` Econ** (`195` senior matches) in domestic career scouting. |

---

## Final Rankings — All 20 Shortlisted Players

### Top 10 Batters (Pressure Reliability Leaderboard)

| Rank | Player | ID | Reliability | Sample Status | Pres Balls | Pres SR | Pres Avg | Death SR | Pace / Spin SR | All-Format Mat | Verified Real T20 Career |
| :---: | :--- | :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **#1** | **Karun Nair** | `930` | **64.1** | Reliable | 92 | **176.1** | **40.5** | 60.0 | 159.4 / 143.6 | 424 | 179m · 3,749r @ 25.5 (SR 135.7) |
| **#2** | **Shimron Hetmyer** | `3297` | **59.1** | Reliable | **935** | 152.0 | 23.7 | **168.2** | **164.6** / 131.5 | **478** | 344m · 6,865r @ 26.4 (SR 143.7) |
| **#3** | **Nitish Rana** | `4246` | **57.0** | Reliable | 550 | 144.4 | 25.6 | **187.7** | 147.9 / 143.3 | 360 | 220m · 5,347r @ 28.4 (SR 137.1) |
| **#4** | **Nehal Wadhera** | `7059` | **49.6** | Reliable | 446 | 132.7 | 21.1 | 157.5 | 129.0 / 138.0 | 102 | 69m · 1,224r @ 24.5 (SR 133.3) |
| **#5** | **Abishek Porel** | `19714` | **49.0** | Reliable | 227 | 134.8 | 19.1 | 172.2 | 156.4 / 123.6 | 116 | 61m · 1,590r @ 30.0 (**SR 151.9**) |
| **#6** | **Kamindu Mendis** | `4904` | **47.4** | Reliable | 382 | 128.5 | 21.4 | 144.9 | 137.5 / 122.6 | 292 | 128m · 2,537r @ 26.4 (+30w) |
| **#7** | **Bevon Jacobs** | `49027` | **47.2** | Reliable | 115 | 136.5 | 22.4 | 160.9 | 160.4 / 124.4 | 105 | 60m · 1,296r @ **34.1** (SR 146.4) |
| **#8** | **Anmolpreet Singh** | `4817` | **42.2** | Provisional (Mod) | 31 | 138.7 | 14.3 | N/A | 127.7 / 111.1 | 198 | 82m · 1,780r @ 27.8 (SR 140.3) |
| **#9** | **Matthew Breetzke** | `6342` | **28.0** | Reliable | 85 | 103.5 | 11.0 | 122.7 | 114.9 / 117.6 | 229 | 146m · 3,712r @ 29.7 (SR 134.2) |
| **#10** | **Danish Malewar** | `48953` | **5.5** | Provisional (V. Low) | 1 | 0.0 | 0.0 | N/A | N/A | 17 | 2m · 2r (15 FC: 1,419r @ **52.6**) |

### Top 10 Bowlers (Pressure Reliability Leaderboard)

| Rank | Player | ID | Reliability | Sample Status | Pres Balls | Pres Econ | Pres Wkts | Death Econ | RHB / LHB Econ | All-Format Mat | Verified Real T20 Career |
| :---: | :--- | :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **#1** | **Wanindu Hasaranga** | `4900` | **67.2** | Reliable | **1,000** | **7.81** | **79** | **8.31** | **7.64** / 8.62 | **361** | 245m · **345w** @ 17.5 (**7.02** Econ) |
| **#2** | **Sonny Baker** | `24473` | **59.8** | Provisional (Mod) | 59 | 5.29 | 5 | 6.62 | 6.91 / **1.88** | 59 | 30m · 37w @ 23.6 (8.88 Econ) |
| **#3** | **Mayank Markande** | `6683` | **52.7** | Reliable | 254 | 8.88 | 17 | 13.00 | 8.98 / 9.29 | 213 | 96m · 94w @ 26.3 (7.91 Econ) |
| **#4** | **Deepak Chahar** | `1813` | **51.2** | Reliable | 420 | 9.20 | 20 | 13.07 | 8.88 / 9.42 | 297 | 174m · 192w @ 25.2 (7.97 Econ) |
| **#5** | **Mahli Beardman** | `38044` | **47.1** | Provisional (V. Low) | 18 | 6.67 | 2 | 6.00 | 8.40 / 8.14 | 25 | 14m · 18w @ 20.0 (8.00 Econ) |
| **#6** | **Nahid Rana** | `37939` | **40.1** | Reliable | 60 | 10.50 | 4 | 9.60 | 10.24 / 8.23 | 105 | 39m · 42w @ 25.3 (7.85 Econ) |
| **#7** | **Akash Deep** | `7473` | **24.0** | Reliable | 187 | 12.58 | 8 | 15.95 | 12.66 / 10.79 | 138 | 53m · 59w @ 26.2 (8.32 Econ) |
| **—** | **Chama Milind** | `3479` | **N/A** | Insufficient (0 BBB) | 0 | N/A | 0 | N/A | N/A | 195 | 82m · **121w** @ 18.2 (**7.52** Econ) |
| **—** | **Shivam Shukla** | `56800` | **N/A** | Insufficient (0 BBB) | 0 | N/A | 0 | N/A | N/A | 18 | 18m · 25w @ 17.5 (**6.87** Econ) |
| **—** | **Naman Tiwari** | `45965` | **N/A** | Insufficient (0 BBB) | 0 | N/A | 0 | N/A | N/A | U19/UP | U19 WC: 6m · 12w (+19w UP T20) |

---

## Empirical Dataset Audit

Every figure is audited dynamically directly from the six supplied relational CSVs (`ball_by_ball.csv`, `matches.csv`, `playing_eleven.csv`, `competition_team_player_mapping.csv`, `teams.csv`, `competitions.csv`):

| Audit Dimension | Verified Empirical Result | Pipeline Safeguard |
| :--- | :--- | :--- |
| **Date Window** | `2022-01-22` → `2026-11-01` | Chronological ordering preserved for recent-form splits |
| **Matches (BBB / Metadata)** | **`867`** with BBB / **`883`** metadata | `16` abandoned/missing-BBB fixtures cleanly excluded from sums |
| **Total Deliveries** | **`200,999`** deliveries (`38` Super Over) | `0` exact duplicate rows; deduplication guard enforced |
| **Competitions / Teams / Players** | **`141`** comps (`5` IPL + `136` T20I) · **`38`** teams · **`1,217`** players | `0` unmatched BBB player IDs (100% referential integrity) |
| **Homonymous Names** | **`7`** duplicate player names across distinct IDs | **All joins strictly use `player_id` — names are never merged** |
| **DLS Revised Matches** | **`23`** rain-affected chases | Uses `revised_target` & `revised_overs` for exact chase RRR |
| **Extras & Cricket Laws** | `wide`, `Overstep` (576), `other` (264), `byes`, `legbyes`, `Penalty` (1) | Legal ball excludes `{wide, Overstep, other}`; batter ball excludes `wide` only; bowler runs exclude `byes`, `legbyes`, `Penalty`, & `extras_2_runs`; bowler wickets exclude `RunOut`, `Retire Out`, `Obstructing the field` |

### Pressure Classification Validation (All 200,999 Deliveries)

| Pressure Category | Deliveries | Share % | Legal Balls | Run Rate | Wickets | Balls / Wicket | Dot % | Boundary % |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Normal** | 95,195 | 47.36% | 91,648 | 8.72 | 4,307 | **21.3** | 38.27% | 18.98% |
| **Moderate Pressure** | 44,729 | 22.25% | 42,953 | 8.54 | 2,109 | **20.4** | 36.33% | 17.53% |
| **High Pressure** | 61,075 | 30.39% | 57,844 | 9.33 | 4,465 | **13.0** | 35.77% | 19.04% |

> **Empirical Proof:** Wickets fall every **13.0 balls** in High Pressure vs. **21.3 balls** in Normal situations (**+64% higher wicket hazard**), proving our pre-delivery context classifier captures real match stress rather than arbitrary over numbers.

---

## Performance & Architecture

```mermaid
flowchart LR
    A["6 Relational CSVs<br/>(or 3.97 MB Cloud Archive)"] --> B["data_cleaning.py<br/>Cricket Laws + ID Joins"]
    B --> C["pressure_model.py<br/>Pre-Delivery RRR / Wkts / Collapse"]
    C --> D["batting_metrics.py & bowling_metrics.py<br/>Phases + Pace/Spin + RHB/LHB"]
    D --> E["reliability_model.py<br/>0-100 Index + Empirical Bayes"]
    E --> F["ranking_model.py<br/>Explainability + 5-Scenario Sensitivity"]
    F --> G["pipeline.py<br/>mtime Binary Cache (0.60s Startup)"]
    G --> H["7-Page Streamlit War Room<br/>+ PDF Dossier + 1080p Video"]
```

- **Sub-Second Startup (`0.60s`):** `analysis/pipeline.py` maintains an mtime-fingerprinted binary cache (`data/.royal_scout_cache.pkl`) paired with zero-copy `@st.cache_resource` memory caching in `ui_components.py` — cutting cold startup from `8.66s` to **`0.60s`** (**14× faster**) and making page switches virtually instantaneous.
- **Cloud-Ready Auto-Extraction:** In cloud environments (Streamlit Community Cloud), `ensure_data_extracted()` unpacks the private `3.97 MB` `data/royal_scout_pack.tar.gz` bundle automatically on first boot.

---

## Interactive 7-Module War Room

| Module | File | Capabilities |
| :--- | :--- | :--- |
| **War Room Home** | `app.py` | Executive KPIs, Top-3 Batter & Bowler Podiums, embedded **1080p Journey Video player + MP4 download**, quick module launch |
| **1. Command Centre** | `pages/1_Command_Centre.py` | Full Reliability bar charts, pressure distribution donut, and 20-player empirical dataset coverage audit |
| **2. Batter Intelligence** | `pages/2_Batter_Intelligence.py` | All 10 batters: 3-tab leaderboards (All-Format Real Career, Dataset Core, Pace/Spin & Phase Splits), cross-player charts, individual dossiers with **Strong & Weak Points** |
| **3. Bowler Intelligence** | `pages/3_Bowler_Intelligence.py` | All 10 bowlers: 3-tab leaderboards (All-Format Real Career, Dataset Core, RHB/LHB & Death Splits), economy/dot charts, dossiers for all 10 including 0-BBB squad bowlers |
| **4. Pressure Lab** | `pages/4_Pressure_Lab.py` | Normal vs. Pressure quadrant scatters, RRR × Wickets-Remaining heatmaps, over-by-over pressure incidence, pure High-Pressure rankings |
| **5. Player Comparison** | `pages/5_Player_Comparison.py` | **Unlimited comparison (2 up to ALL 10 Batters, ALL 10 Bowlers, or ALL 20 Players simultaneously)** across All-Format Career Radars, Multi-Format Bars, Pace/Spin & RHB/LHB Matchups, auto-transposing matrices, and side-by-side **Strong/Weak Points** |
| **6. Final Scouting Board** | `pages/6_Scouting_Board.py` | Interactive sidebar **Reliability Weight Sliders**, Top-10 Batters & Bowlers scouting cards, pairwise explainability engine, CSV exports |
| **7. Methodology & Audit** | `pages/7_Methodology.py` | Empirical CSV audit, cricket law formulas, Empirical Bayes shrinkage curve, and **5-scenario weight sensitivity analysis** |

---

## Repository Structure

```text
ROYAL-SCOUT/
├── app.py                                      # War Room Home + Top-3 Podiums + Embedded 1080p Showcase Video
├── ui_components.py                            # Broadcast RR design system, custom sidebar rail & zero-copy cache
├── requirements.txt                            # Python dependencies
├── Dockerfile                                  # Containerized production deployment config
├── railway.json                                # Railway build/healthcheck config
├── .streamlit/config.toml                      # Native Streamlit dark-royal theme
├── analysis/
│   ├── constants.py                            # 20-player shortlist, pressure thresholds, weights & external bio
│   ├── data_cleaning.py                        # Cricket-law delivery cleaning, extras, wickets & cloud auto-extract
│   ├── data_validation.py                      # Empirical dataset audit, safe player_id matching & coverage registry
│   ├── pressure_model.py                       # Vectorized pre-delivery Match-Context Pressure Engine
│   ├── batting_metrics.py                      # Overall, phase, chase, Pace vs Spin & pressure batting metrics
│   ├── bowling_metrics.py                      # Overall, phase, defending, RHB vs LHB & pressure bowling metrics
│   ├── reliability_model.py                    # 0–100 Reliability Index with Empirical Bayes shrinkage
│   ├── ranking_model.py                        # Top-10 rankings, explainability & 5-scenario weight sensitivity
│   ├── external_career_stats.py                # Verified 2026 All-Format Career tables + Strong & Weak Points (all 20)
│   └── pipeline.py                             # Unified orchestration pipeline + mtime-validated binary disk cache
├── pages/
│   ├── 1_Command_Centre.py
│   ├── 2_Batter_Intelligence.py
│   ├── 3_Bowler_Intelligence.py
│   ├── 4_Pressure_Lab.py
│   ├── 5_Player_Comparison.py
│   ├── 6_Scouting_Board.py
│   └── 7_Methodology.py
├── assets/
│   ├── logo.png                                # High-res ROYAL SCOUT crest (PDF & Video)
│   ├── logo.py                                 # Base64 SVG data-URI sidebar crest renderer
│   ├── fetch_player_images.py                  # Verified Wikimedia Commons portrait fetcher
│   ├── image_sources.json                      # Portrait provenance, licenses & credits
│   └── player_images/                          # Cached verified 320×320 portraits (9 verified portraits)
├── reports/
│   ├── generate_report.py                      # ReportLab 14-section PDF dossier + CSV leaderboard generator
│   ├── generate_video.py                       # 1080p 24fps narrated War-Room showcase video generator (FFmpeg)
│   └── generated_reports/
│       ├── royal_scout_report.pdf              # Competition-ready PDF Scouting Dossier
│       └── ROYAL_SCOUT_IPL2027_Journey.mp4     # 7-scene 1080p broadcast-loud (-15.9 dB) Journey Video
└── tests/
    ├── test_data_cleaning.py                   # Delivery legality, extras, bowler wickets & alias/homonym guards
    ├── test_cricket_metrics.py                 # Hand-calculated formulas + 5-batter/5-bowler raw CSV reconciliation
    ├── test_pressure_model.py                  # Context-aware pressure rules (5 off 30 vs 50 off 18, Super Overs)
    └── test_reliability_model.py               # Normalization, shrinkage monotonicity & missing-data safety
```

---

## Quick Start & Commands

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Launch the Interactive Dashboard Locally
```bash
streamlit run app.py
```

### 3. Run the Full Automated Test & Raw-CSV Reconciliation Suite
```bash
python -m pytest tests/ -v
```

### 4. Regenerate PDF Scouting Dossier & CSV Leaderboards
```bash
python reports/generate_report.py
```

### 5. Regenerate the 1080p Narrated War-Room Showcase Video *(requires `ffmpeg`)*
```bash
python reports/generate_video.py
```

---

## Verification & Quality Assurance

- **22 / 22 Automated Tests Passed (`pytest tests/ -v`):**
  - Hand-calculated batting & bowling formula verification (wides, Overstep/other no-balls, byes, leg-byes, non-striker run-outs).
  - Independent raw-CSV reconciliation against `ball_by_ball.csv` across 5 batters (`Shimron Hetmyer`, `Nitish Rana`, `Kamindu Mendis`, `Nehal Wadhera`, `Karun Nair`) and 5 bowlers (`Wanindu Hasaranga`, `Deepak Chahar`, `Mayank Markande`, `Akash Deep`, `Nahid Rana`), including `vs_rhb_balls + vs_lhb_balls == legal_balls` conservation.
  - All 20 shortlisted players validated for complete multi-format career tables, ≥3 data-backed Strong Points, and ≥3 Weak Points to Work On.
  - Pressure context edge-case tests (`5 off 30 → Normal`, `50 off 18 → High Pressure`, collapse chases, Super Overs).
  - Empirical Bayes shrinkage monotonicity & small-sample protection tests.
- **8 / 8 Streamlit Pages Verified Headlessly (`streamlit.testing.v1.AppTest`):** Zero exceptions and zero PyArrow/deprecation warnings across `app.py`, `pages/1–7`, multipage navigation, and simultaneous All-10 / All-20 Player Comparison modes.
- **Broadcast Video Loudness & Frame Inspection:** Verified `mean_volume: -15.9 dB` / `max_volume: -2.3 dB` and visually inspected rendered 1080p keyframes for zero text clipping or overlap.

---

## Data Provenance & No-Fabrication Policy

- **Strict Provenance Separation:** All **Reliability Index (`0–100`)** scores are computed **exclusively** from the supplied 2022–2026 competition ball-by-ball dataset. Verified 2026 All-Format Career stats (CricTracker / ESPNcricinfo / ICC) are displayed in clearly labeled reference sections and never alter empirical pressure rankings.
- **Zero Fabrication:** Zero-delivery squad members (`Chama Milind`, `Shivam Shukla`, `Naman Tiwari`) are explicitly flagged **Insufficient Data (0 BBB)** and remain unranked empirically; low-sample players (`Sonny Baker`, `Mahli Beardman`, `Anmolpreet Singh`, `Danish Malewar`) carry visible **Provisional** badges and Empirical Bayes shrinkage.
- **Privacy:** Uncompressed raw CSVs and local cache files stay excluded via `.gitignore`; the repository is kept **Private** on GitHub while the interactive dashboard is served cleanly via Streamlit Community Cloud.

---

<div align="center">
<b>Built with Python · Streamlit · Plotly · Pandas · ReportLab · FFmpeg</b><br/>
<i>Halla Bol · IPL 2027 Pressure Performance Intelligence</i>
</div>
