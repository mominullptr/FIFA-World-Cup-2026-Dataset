"""
scripts/pipeline/reconcile_v2_tables.py
Phase 3: Reconcile all 12 normalized (3NF) tables, enforce 5-way mathematical parity,
and build Universal Master Dataset exports (CSV & Snappy Parquet).
"""

import subprocess
import sys
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_CSV_DIR = ROOT_DIR / "data" / "csv"
DATA_ML_DIR = ROOT_DIR / "data" / "ml"
DATA_UNIVERSAL_DIR = ROOT_DIR / "data" / "universal"
DATA_UNIVERSAL_DIR.mkdir(parents=True, exist_ok=True)


def sync_matches_detailed():
    print("[1/5] Syncing matches_detailed.csv from matches.csv and lookup tables...")
    matches_df = pd.read_csv(DATA_CSV_DIR / "matches.csv")
    teams_df = pd.read_csv(DATA_CSV_DIR / "teams.csv")
    venues_df = pd.read_csv(DATA_CSV_DIR / "venues.csv")
    stages_df = pd.read_csv(DATA_CSV_DIR / "tournament_stages.csv")
    refs_df = pd.read_csv(DATA_CSV_DIR / "referees.csv")
    players_df = pd.read_csv(DATA_CSV_DIR / "squads_and_players.csv")
    lu_df = pd.read_csv(DATA_CSV_DIR / "match_lineups.csv")

    for col in ["home_score", "away_score", "home_penalty_score", "away_penalty_score", "player_of_the_match_id"]:
        matches_df[col] = pd.to_numeric(matches_df[col], errors="coerce").astype("Int64")

    team_map = teams_df.set_index("team_id").to_dict("index")
    venue_map = venues_df.set_index("venue_id").to_dict("index")
    stage_map = stages_df.set_index("stage_id")["stage_name"].to_dict()
    ref_map = refs_df.set_index("referee_id")["name"].to_dict()
    player_map = dict(zip(players_df["player_id"], players_df["player_name"]))

    gk_lu = lu_df[(lu_df["is_starting_xi"] == 1) & (lu_df["tactical_position"] == "GK")]
    gk_map = {(int(r["match_id"]), int(r["team_id"])): player_map.get(int(r["player_id"]), "") for _, r in gk_lu.iterrows()}

    detailed_rows = []
    for _, m in matches_df.iterrows():
        mid = int(m["match_id"])
        hid = int(m["home_team_id"])
        aid = int(m["away_team_id"])
        vid = int(m["venue_id"])
        sid = int(m["stage_id"])
        potm_id = int(m["player_of_the_match_id"]) if pd.notna(m["player_of_the_match_id"]) else None
        detailed_rows.append({
            "match_id": mid,
            "date": m["date"],
            "kickoff_time_utc": m["kickoff_time_utc"],
            "stage_name": stage_map[sid],
            "stadium_name": venue_map[vid]["stadium_name"],
            "city": venue_map[vid]["city"],
            "country": venue_map[vid]["country"],
            "home_team_name": team_map[hid]["team_name"],
            "home_fifa_code": team_map[hid]["fifa_code"],
            "away_team_name": team_map[aid]["team_name"],
            "away_fifa_code": team_map[aid]["fifa_code"],
            "home_score": m["home_score"],
            "away_score": m["away_score"],
            "home_penalty_score": m["home_penalty_score"],
            "away_penalty_score": m["away_penalty_score"],
            "status": m["status"],
            "result_type": m["result_type"],
            "home_xg": m["home_xg"],
            "away_xg": m["away_xg"],
            "home_goalkeeper": gk_map.get((mid, hid), ""),
            "away_goalkeeper": gk_map.get((mid, aid), ""),
            "player_of_the_match_name": player_map.get(potm_id, "") if potm_id else "",
            "referee_name": ref_map[int(m["referee_id"])],
        })

    new_detailed_df = pd.DataFrame(detailed_rows)
    for col in ["home_score", "away_score", "home_penalty_score", "away_penalty_score"]:
        new_detailed_df[col] = pd.to_numeric(new_detailed_df[col], errors="coerce").astype("Int64")
    new_detailed_df.to_csv(DATA_CSV_DIR / "matches_detailed.csv", index=False)
    print("  [OK] matches_detailed.csv synced (104 rows).")


def recompute_player_stats():
    print("\n[2/5] Recomputing player_stats.csv via exact GROUP BY aggregations...")
    subprocess.run(
        [sys.executable, str(ROOT_DIR / "scripts" / "pipeline" / "generate_player_stats.py")],
        check=True,
    )


def reconcile_match_team_stats():
    print("\n[3/5] Reconciling match_team_stats.csv with exact 5-way parity columns...")
    tstats = pd.read_csv(DATA_CSV_DIR / "match_team_stats.csv")
    events = pd.read_csv(DATA_CSV_DIR / "match_events.csv")
    lineups = pd.read_csv(DATA_CSV_DIR / "match_lineups.csv")
    matches = pd.read_csv(DATA_CSV_DIR / "matches.csv")
    players = pd.read_csv(DATA_CSV_DIR / "squads_and_players.csv")
    player_name_map = dict(zip(players["player_id"], players["player_name"]))

    parity_cols = ["goals", "own_goals", "goals_for", "goals_against", "assists", "yellow_cards", "second_yellow_cards", "red_cards", "minutes_played"]
    tstats = tstats[[c for c in tstats.columns if c not in parity_cols]]

    ev_valid = events[events["team_id"].notna()].copy()
    ev_valid["team_id"] = ev_valid["team_id"].astype(int)
    ev_pivot = (
        ev_valid.groupby(["match_id", "team_id", "event_type"])
        .size()
        .unstack(fill_value=0)
        .reset_index()
    )
    for et in ["Goal", "Own Goal", "Assist", "Yellow Card", "Second Yellow Card", "Red Card"]:
        if et not in ev_pivot.columns:
            ev_pivot[et] = 0
    ev_pivot["total_red_dismissals"] = ev_pivot["Red Card"] + ev_pivot["Second Yellow Card"]
    ev_pivot = ev_pivot[["match_id", "team_id", "Goal", "Own Goal", "Assist", "Yellow Card", "Second Yellow Card", "total_red_dismissals"]].rename(
        columns={
            "Goal": "goals",
            "Own Goal": "own_goals",
            "Assist": "assists",
            "Yellow Card": "yellow_cards",
            "Second Yellow Card": "second_yellow_cards",
            "total_red_dismissals": "red_cards",
        }
    )

    mins_agg = lineups.groupby(["match_id", "team_id"])["minutes_played"].sum().reset_index()

    match_team_scores = []
    for _, m in matches.iterrows():
        mid = int(m["match_id"])
        hid = int(m["home_team_id"])
        aid = int(m["away_team_id"])
        hs = int(m["home_score"])
        as_ = int(m["away_score"])
        potm_id = int(m["player_of_the_match_id"]) if pd.notna(m["player_of_the_match_id"]) else None
        potm_name = player_name_map.get(potm_id, "") if potm_id else ""
        match_team_scores.append({"match_id": mid, "team_id": hid, "goals_for": hs, "goals_against": as_, "_potm_sync": potm_name})
        match_team_scores.append({"match_id": mid, "team_id": aid, "goals_for": as_, "goals_against": hs, "_potm_sync": potm_name})
    scores_df = pd.DataFrame(match_team_scores)

    merged = tstats.merge(ev_pivot, on=["match_id", "team_id"], how="left")
    merged = merged.merge(mins_agg, on=["match_id", "team_id"], how="left")
    merged = merged.merge(scores_df, on=["match_id", "team_id"], how="left")

    for col in ["goals", "own_goals", "goals_for", "goals_against", "assists", "yellow_cards", "second_yellow_cards", "red_cards", "minutes_played"]:
        merged[col] = merged[col].fillna(0).astype(int)

    merged["player_of_the_match"] = merged["_potm_sync"]
    merged = merged.drop(columns=["_potm_sync"])

    ordered_cols = [
        "match_id", "team_id", "goals", "own_goals", "goals_for", "goals_against",
        "assists", "yellow_cards", "second_yellow_cards", "red_cards", "minutes_played",
        "possession_pct", "total_shots", "shots_on_target", "corners",
        "fouls", "offsides", "saves", "player_of_the_match", "data_source", "last_updated"
    ]
    merged = merged[ordered_cols].sort_values(["match_id", "team_id"]).reset_index(drop=True)
    merged.to_csv(DATA_CSV_DIR / "match_team_stats.csv", index=False)
    print(
        f"  [OK] match_team_stats.csv reconciled (208 rows): "
        f"YC={merged['yellow_cards'].sum()}, 2Y={merged['second_yellow_cards'].sum()}, "
        f"RC={merged['red_cards'].sum()}, Goals={merged['goals'].sum()}, OG={merged['own_goals'].sum()}, "
        f"Assists={merged['assists'].sum()}, Mins={merged['minutes_played'].sum()}"
    )


def rebuild_ml_features():
    print("\n[4/5] Rebuilding ML zero-leakage feature & target matrices...")
    subprocess.run(
        [sys.executable, str(ROOT_DIR / "scripts" / "pipeline" / "generate_prediction_features.py")],
        check=True,
    )


def build_universal_exports():
    print("\n[5/5] Building Universal Master Dataset exports (CSV & Snappy Parquet)...")
    matches = pd.read_csv(DATA_CSV_DIR / "matches.csv")
    stages = pd.read_csv(DATA_CSV_DIR / "tournament_stages.csv")
    venues = pd.read_csv(DATA_CSV_DIR / "venues.csv")
    refs = pd.read_csv(DATA_CSV_DIR / "referees.csv")
    teams = pd.read_csv(DATA_CSV_DIR / "teams.csv")
    tstats = pd.read_csv(DATA_CSV_DIR / "match_team_stats.csv")
    players = pd.read_csv(DATA_CSV_DIR / "squads_and_players.csv")
    pstats = pd.read_csv(DATA_CSV_DIR / "player_stats.csv")

    um = matches.merge(stages, on="stage_id", how="left")
    um = um.merge(
        venues.rename(columns={"country": "venue_country", "city": "venue_city"}),
        on="venue_id",
        how="left",
    )
    um = um.merge(
        refs.rename(columns={"name": "referee_name", "country": "referee_country", "avg_cards_per_game": "referee_avg_cards_per_game"}),
        on="referee_id",
        how="left",
    )

    home_teams = teams.add_prefix("home_").rename(columns={"home_team_id": "home_team_id"})
    away_teams = teams.add_prefix("away_").rename(columns={"away_team_id": "away_team_id"})
    um = um.merge(home_teams, on="home_team_id", how="left")
    um = um.merge(away_teams, on="away_team_id", how="left")

    stat_cols = [
        "goals", "own_goals", "assists", "yellow_cards", "second_yellow_cards", "red_cards", "minutes_played",
        "possession_pct", "total_shots", "shots_on_target", "corners", "fouls", "offsides", "saves"
    ]
    home_ts = tstats[["match_id", "team_id"] + stat_cols].rename(
        columns={**{c: f"home_{c}" for c in stat_cols}, "team_id": "home_team_id"}
    )
    away_ts = tstats[["match_id", "team_id"] + stat_cols].rename(
        columns={**{c: f"away_{c}" for c in stat_cols}, "team_id": "away_team_id"}
    )
    um = um.merge(home_ts, on=["match_id", "home_team_id"], how="left")
    um = um.merge(away_ts, on=["match_id", "away_team_id"], how="left")

    potm_map = dict(zip(players["player_id"], players["player_name"]))
    um["player_of_the_match_name"] = um["player_of_the_match_id"].map(potm_map).fillna("")

    um["total_goals"] = um["home_goals"] + um["away_goals"]
    um["total_own_goals"] = um["home_own_goals"] + um["away_own_goals"]
    um["total_match_goals"] = um["home_score"] + um["away_score"]
    um["total_assists"] = um["home_assists"] + um["away_assists"]
    um["total_yellow_cards"] = um["home_yellow_cards"] + um["away_yellow_cards"]
    um["total_second_yellow_cards"] = um["home_second_yellow_cards"] + um["away_second_yellow_cards"]
    um["total_red_cards"] = um["home_red_cards"] + um["away_red_cards"]
    um["total_minutes_played"] = um["home_minutes_played"] + um["away_minutes_played"]

    for col in ["home_score", "away_score", "home_penalty_score", "away_penalty_score", "player_of_the_match_id"]:
        um[col] = pd.to_numeric(um[col], errors="coerce").astype("Int64")

    um_csv = DATA_UNIVERSAL_DIR / "fifa_wc2026_universal_matches.csv"
    um_pq = DATA_UNIVERSAL_DIR / "fifa_wc2026_universal_matches.parquet"
    um.to_csv(um_csv, index=False)
    um.to_parquet(um_pq, compression="snappy", index=False)

    up = players.merge(teams, on="team_id", how="left")
    pstats_cols = [
        "player_id", "matches_played", "matches_started", "minutes_played",
        "goals", "assists", "shots", "shots_on_target",
        "yellow_cards", "second_yellow_cards", "red_cards", "penalty_goals", "own_goals",
        "clean_sheets", "saves", "goals_conceded", "average_rating",
        "data_source", "last_verified"
    ]
    up = up.rename(columns={"goals": "pre_tournament_goals"}).merge(pstats[pstats_cols], on="player_id", how="left")
    for col in ["clean_sheets", "saves", "goals_conceded"]:
        up[col] = pd.Series(up[col], dtype="Int64")

    up_csv = DATA_UNIVERSAL_DIR / "fifa_wc2026_universal_players.csv"
    up_pq = DATA_UNIVERSAL_DIR / "fifa_wc2026_universal_players.parquet"
    up.to_csv(up_csv, index=False)
    up.to_parquet(up_pq, compression="snappy", index=False)

    print(f"  [OK] {um_csv.name} & .parquet ({len(um)} rows x {len(um.columns)} cols)")
    print(f"  [OK] {up_csv.name} & .parquet ({len(up)} rows x {len(up.columns)} cols)")


def main():
    print("====================================================")
    print("PHASE 3: UNIVERSAL ARCHITECTURE & 5-WAY PARITY BUILD")
    print("====================================================\n")
    sync_matches_detailed()
    recompute_player_stats()
    reconcile_match_team_stats()
    rebuild_ml_features()
    build_universal_exports()
    print("\n[COMPLETE] Phase 3 Finished Successfully!")


if __name__ == "__main__":
    main()
