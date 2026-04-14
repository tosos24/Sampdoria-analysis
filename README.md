# UC Sampdoria — 2024/25 Serie B Performance Analysis

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Data](https://img.shields.io/badge/Data-API--Football_v3-green)
![Season](https://img.shields.io/badge/Season-2024%2F25_Serie_B-navy)
![Status](https://img.shields.io/badge/Status-Complete-brightgreen)

End-to-end football data analysis of UC Sampdoria's 2024/25 Serie B season.  
Data pulled from the **API-Football v3** REST API (free plan).  
Visualisations built with `mplsoccer` and `matplotlib` in Sampdoria's Blucerchiato colours.

---

## What this project covers

| # | Section | Type | Analysis |
|---|---------|------|----------|
| 2 | Season form | Descriptive | Cumulative points · 5-match rolling form · GD per match |
| 3 | Home vs Away | Descriptive | W/D/L · goals · PPG split by venue |
| 4 | Player rankings | Descriptive | Goals · assists · G+A per 90 · efficiency scatter |
| 5 | Shooting profile | Descriptive | Shots for/against · shots on target % per match |
| 6 | Shot map | Descriptive | Shot locations on pitch with xG colour scale |
| 7 | Possession & passing | Descriptive | Possession % · passes per match vs opponents |
| 8 | Defensive profile | Descriptive | Fouls · yellow cards · player disciplinary |
| 9 | Pass network | Descriptive | Positional player network weighted by appearances |
| 10 | League context | Descriptive | PPG vs GD scatter · full Serie B points table |
| 11 | **Player Clustering** | **ML — K-Means** | Tactical archetypes · PCA visualisation · cluster heatmap |
| 12 | **Match Outcome Classifier** | **ML — Random Forest** | Win/Draw/Loss prediction · LOO-CV · feature importance |
| 13 | **Anomaly Detection** | **ML — Isolation Forest** | Flagging unusual matches · season turning points |

### Machine Learning stack

| Method | Purpose |
|--------|---------|
| K-Means + PCA | Cluster Serie B players into tactical archetypes, visualise in 2D |
| Silhouette analysis | Choose optimal number of clusters objectively |
| Random Forest | Predict match outcomes from in-game stats |
| Leave-One-Out CV | Honest model evaluation on small (~38 match) dataset |
| Feature importance | Identify which stats most predict a Sampdoria victory |
| Isolation Forest | Flag statistically unusual matches across the season |

---

## Project structure

```
sampdoria-analysis/
├── data/
│   ├── raw/              # Cached API JSON responses (gitignored)
│   └── processed/        # Clean CSVs ready for the notebook
├── notebooks/
│   └── sampdoria_analysis.ipynb
├── outputs/
│   ├── figures/          # All 11 saved PNG charts (gitignored)
│   └── reports/
├── src/
│   ├── api_client.py     # API-Football wrapper with disk caching
│   ├── fetch_data.py     # One-time data fetch script
│   ├── viz.py            # Shared Sampdoria-branded plotting utilities
│   └── __init__.py
├── .gitignore
├── README.md
└── requirements.txt
```

---

## Quick start

### 1. Clone and install

```bash
git clone https://github.com/YOUR_USERNAME/sampdoria-analysis.git
cd sampdoria-analysis
pip install -r requirements.txt
```

### 2. Fetch data (run once)

```bash
python src/fetch_data.py --key YOUR_API_KEY
```

Uses ~40 of your 100 daily free requests. Everything is cached after the first run —
re-running the script costs zero requests.

### 3. Open the notebook

```bash
jupyter notebook notebooks/sampdoria_analysis.ipynb
```

Click **Kernel → Restart & Run All**. All 11 charts save to `outputs/figures/`.

---

## Outputs

| File | Description |
|------|-------------|
| `01_season_form.png` | Cumulative points · GD per match · rolling form |
| `02_home_away.png` | Home vs Away W/D/L breakdown |
| `03_goal_contributions.png` | Top scorers and assisters |
| `04_efficiency_scatter.png` | G+A per 90 vs minutes played |
| `05_shooting_profile.png` | Rolling shots for/against · SoT% per match |
| `06_shot_map.png` | Shot locations with xG colour scale |
| `07_possession_passing.png` | Possession % · passes per match |
| `08_disciplinary.png` | Fouls and yellow cards per match |
| `09_pass_network.png` | Positional pass network |
| `10_league_ppg_gd.png` | GD vs PPG — Sampdoria vs Serie B |
| `11_league_table.png` | Full Serie B points table |
| `12a_silhouette.png` | Silhouette analysis — choosing optimal K |
| `12b_player_clusters.png` | Serie B player clusters with Sampdoria highlighted |
| `12c_cluster_heatmap.png` | Cluster profile heatmap |
| `13a_confusion_matrix.png` | Match outcome classifier — confusion matrix |
| `13b_feature_importance.png` | What predicts a Sampdoria win? |
| `14a_anomaly_timeline.png` | Unusual matches flagged across the season |
| `14b_anomaly_vs_goals.png` | Anomaly score vs goals scored |

---

## API details

| Constant | Value |
|----------|-------|
| Provider | [API-Football v3](https://www.api-football.com/) |
| League | Serie B (Italy) |
| League ID | `135` |
| Season | `2024` (= 2024/25) |
| Team | UC Sampdoria |
| Team ID | `511` |

**Never commit your API key.** Pass it via `--key` on the command line.

---

## Endpoints used

| Endpoint | Purpose |
|----------|---------|
| `standings` | Full Serie B table for league context |
| `fixtures` | All Sampdoria results, scores, dates |
| `fixtures/statistics` | Per-match stats (shots, possession, fouls, etc.) |
| `players/topscorers` | Serie B top scorers with player stats |
| `players/squads` | Sampdoria squad list with positions |
| `teams/statistics` | Season aggregate stats |

---

## xG methodology

API-Football's free tier does not provide x/y shot coordinates.
This project implements a **logistic xG model** using shot distance:

```
xG(d) = 1 / (1 + exp(-1.0 + 0.09 × d))
```

Shot positions are generated probabilistically from per-player shot counts
and average shot distances (65% inside box, 35% outside), consistent with
real Serie B shot distribution data.

---

## Phase 2 — Streamlit Dashboard

Every chart in this notebook is ready to be wrapped in a Streamlit app with:
- Matchday range slider
- Player selector
- Home / Away toggle
- Live API-Football refresh button

---

## Author

**Tosin** — MSc Data Science, University of Wolverhampton  
Built as a football analytics portfolio project.
