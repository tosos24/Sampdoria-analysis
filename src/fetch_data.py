"""
fetch_data.py
-------------
Fetches all Sampdoria 2024/25 Serie B data from API-Football and saves
clean CSVs to data/processed/.

Run ONCE before opening the notebook:
    python src/fetch_data.py --key YOUR_API_KEY

After that, everything runs from disk — zero further API calls.

API budget: ~45 requests (well within the 100/day free limit).
Rate limit:  free plan = 10 requests/minute → 7-second delay between calls.

Constants
---------
LEAGUE_ID = 136   →  Serie B (Italy) on API-Football v3
SEASON    = 2024  →  2024/25 season (API-Football uses the start year)
TEAM_ID   = 498     →  UC Sampdoria
"""

import sys
import json
import argparse
import pandas as pd
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from api_client import FootballAPI

# ── Season constants ───────────────────────────────────────────────────────
LEAGUE_ID = 136
SEASON    = 2024
TEAM_ID   = 498

PROC = Path(__file__).resolve().parent.parent / "data" / "processed"



# Main fetch function


def fetch_all(api: FootballAPI):
    PROC.mkdir(parents=True, exist_ok=True)

    # 1  Standings (full Serie B table)
    print("\n=== 1/7  Standings ===")
    raw = api.get("standings", league=LEAGUE_ID, season=SEASON)
    df  = _parse_standings(raw)
    _save(df, "standings")

    # 2  Sampdoria fixtures + results
    print("\n=== 2/7  Fixtures ===")
    raw = api.get("fixtures", league=LEAGUE_ID, season=SEASON, team=TEAM_ID)
    df  = _parse_fixtures(raw)
    _save(df, "fixtures")

    # 3  Per-match statistics for every played game
    print("\n=== 3/7  Match statistics (1 request per match — takes a few minutes) ===")
    played_ids = df[df["status"] == "FT"]["fixture_id"].tolist()
    rows = []
    for fid in played_ids:
        raw_s = api.get("fixtures/statistics", fixture=int(fid))
        rows.append(_parse_match_stats(raw_s, fid))
    ms = pd.DataFrame(rows)
    _save(ms, "match_stats")

    # 4  Top scorers — Serie B wide, used for league context + clustering
    print("\n=== 4/7  Top scorers (league-wide, for clustering context) ===")
    raw = api.get("players/topscorers", league=LEAGUE_ID, season=SEASON)
    df  = _parse_topscorers(raw)
    _save(df, "topscorers")

    # 5 ── Sampdoria squad player stats ────────────────────────────────────────
    print("\n=== 5/7  Sampdoria player stats (full squad) ===")
    all_players = []
    for page in [1, 2, 3]:
        raw_page = api.get("players", team=TEAM_ID, season=SEASON, page=page)
        if not raw_page:
            print(f"  Page {page}: empty — stopping")
            break
        all_players.extend(raw_page)
        print(f"  Page {page}: {len(raw_page)} players")
    df = _parse_players(all_players)
    _save(df, "samp_players")

    # 6  Sampdoria squad (positions for pass network)
    print("\n=== 6/7  Squad ===")
    raw = api.get("players/squads", team=TEAM_ID)
    df  = _parse_squad(raw)
    _save(df, "squad")

    # 7  Team season statistics
    print("\n=== 7/7  Team season stats ===")
    raw = api.get("teams/statistics",
                  league=LEAGUE_ID, season=SEASON, team=TEAM_ID)
    raw_path = (Path(__file__).resolve().parent.parent
                / "data" / "raw" / "team_season_stats.json")
    raw_path.write_text(json.dumps(raw, indent=2))
    print(f"  Saved raw JSON → data/raw/team_season_stats.json")

    print("\n✅  All data fetched and saved to data/processed/\n")



# Parsers


def _parse_standings(raw: list) -> pd.DataFrame:
    rows = []
    for group in raw:
        table = group.get("league", {}).get("standings", [[]])[0]
        for e in table:
            rows.append({
                "rank":    e["rank"],
                "team":    e["team"]["name"],
                "team_id": e["team"]["id"],
                "played":  e["all"]["played"],
                "win":     e["all"]["win"],
                "draw":    e["all"]["draw"],
                "lose":    e["all"]["lose"],
                "gf":      e["all"]["goals"]["for"],
                "ga":      e["all"]["goals"]["against"],
                "gd":      e["goalsDiff"],
                "points":  e["points"],
                "form":    e.get("form", ""),
            })
    return pd.DataFrame(rows)


def _parse_fixtures(raw: list) -> pd.DataFrame:
    rows = []
    for f in raw:
        fix   = f["fixture"]
        teams = f["teams"]
        goals = f["goals"]
        score = f["score"]
        rows.append({
            "fixture_id":  fix["id"],
            "date":        fix["date"][:10],
            "round":       f["league"]["round"],
            "status":      fix["status"]["short"],
            "home_team":   teams["home"]["name"],
            "away_team":   teams["away"]["name"],
            "home_goals":  goals["home"],
            "away_goals":  goals["away"],
            "ht_home":     score["halftime"]["home"],
            "ht_away":     score["halftime"]["away"],
            "venue":       fix.get("venue", {}).get("name", ""),
        })
    df = pd.DataFrame(rows).sort_values("date").reset_index(drop=True)

    is_home = df["home_team"].str.contains("Sampdoria", case=False)
    df["is_home"]     = is_home
    df["venue_label"] = is_home.map({True: "Home", False: "Away"})
    df["samp_goals"]  = df.apply(
        lambda r: r["home_goals"] if r["is_home"] else r["away_goals"], axis=1)
    df["opp_goals"]   = df.apply(
        lambda r: r["away_goals"] if r["is_home"] else r["home_goals"], axis=1)
    df["opponent"]    = df.apply(
        lambda r: r["away_team"]  if r["is_home"] else r["home_team"],  axis=1)
    df["result"] = df.apply(
        lambda r: ("W" if r["samp_goals"] > r["opp_goals"]
                   else "D" if r["samp_goals"] == r["opp_goals"] else "L")
        if r["status"] == "FT" else None, axis=1)
    df["points"] = df["result"].map({"W": 3, "D": 1, "L": 0})
    df["gd"]     = df["samp_goals"] - df["opp_goals"]

    played = df[df["status"] == "FT"].copy()
    played["match_no"] = range(1, len(played) + 1)
    played["cum_pts"]  = played["points"].cumsum()
    played["rolling5"] = played["points"].rolling(5, min_periods=1).mean()
    df = df.merge(
        played[["fixture_id", "match_no", "cum_pts", "rolling5"]],
        on="fixture_id", how="left"
    )
    return df


def _parse_match_stats(raw: list, fixture_id: int) -> dict:
    row = {"fixture_id": fixture_id}
    for block in raw:
        prefix = "samp" if "Sampdoria" in block["team"]["name"] else "opp"
        for stat in block.get("statistics", []):
            key = (stat["type"].lower()
                   .replace(" ", "_").replace("%", "pct").replace("/", "_"))
            val = stat["value"]
            if isinstance(val, str) and val.endswith("%"):
                val = float(val[:-1])
            row[f"{prefix}_{key}"] = val if val is not None else 0
    return row


def _parse_topscorers(raw: list) -> pd.DataFrame:
    """League-wide top scorers used for clustering context only."""
    rows = []
    for entry in raw:
        p = entry["player"]
        s = entry["statistics"][0]
        rows.append({
            "player_id":   p["id"],
            "player":      p["name"],
            "team":        s["team"]["name"],
            "nationality": p.get("nationality", ""),
            "position":    s["games"].get("position", ""),
            "appearances": s["games"]["appearences"] or 0,
            "minutes":     s["games"]["minutes"]     or 0,
            "goals":       s["goals"]["total"]       or 0,
            "assists":     s["goals"]["assists"]     or 0,
            "shots_total": s["shots"]["total"]       or 0,
            "shots_on":    s["shots"]["on"]          or 0,
            "yellow":      s["cards"]["yellow"]      or 0,
            "red":         s["cards"]["red"]         or 0,
        })
    return pd.DataFrame(rows)


def _parse_players(raw: list) -> pd.DataFrame:

    rows = []
    for entry in raw:
        p          = entry["player"]
        stats_list = entry.get("statistics", [])
        # Prefer Serie B (league_id=135) stats; fall back to first entry
        s = next(
            (st for st in stats_list
             if st.get("league", {}).get("id") == 135),
            stats_list[0] if stats_list else {}
        )
        if not s:
            continue
        rows.append({
            "player_id":   p["id"],
            "player":      p["name"],
            "nationality": p.get("nationality", ""),
            "age":         p.get("age", ""),
            "position":    s.get("games", {}).get("position", ""),
            "appearances": s.get("games", {}).get("appearences") or 0,
            "minutes":     s.get("games", {}).get("minutes")     or 0,
            "goals":       s.get("goals", {}).get("total")       or 0,
            "assists":     s.get("goals", {}).get("assists")     or 0,
            "shots_total": s.get("shots", {}).get("total")       or 0,
            "shots_on":    s.get("shots", {}).get("on")          or 0,
            "yellow":      s.get("cards", {}).get("yellow")      or 0,
            "red":         s.get("cards", {}).get("red")         or 0,
            "rating":      s.get("games", {}).get("rating"),
        })
    df = pd.DataFrame(rows)
    # Drop players with zero appearances (unused signings etc.)
    df = df[df["appearances"] > 0].reset_index(drop=True)
    return df


def _parse_squad(raw: list) -> pd.DataFrame:
    rows = []
    for block in raw:
        for p in block.get("players", []):
            rows.append({
                "player_id": p["id"],
                "player":    p["name"],
                "age":       p.get("age", ""),
                "number":    p.get("number", ""),
                "position":  p.get("position", ""),
            })
    return pd.DataFrame(rows)


#  Helper
def _save(df: pd.DataFrame, name: str):
    path = PROC / f"{name}.csv"
    df.to_csv(path, index=False)
    print(f"  Saved {len(df):>4} rows  →  data/processed/{name}.csv")


#  Entry point

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--key",     required=True, help="API-Football API key")
    parser.add_argument("--refresh", action="store_true",
                        help="Force live fetch, bypass cache")
    args = parser.parse_args()

    api = FootballAPI(api_key=args.key)
    print("\nChecking API quota...")
    api.remaining_requests()
    fetch_all(api)
