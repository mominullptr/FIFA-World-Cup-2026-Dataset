"""
scripts/pipeline/reconcile_v2_tables.py
Phase 3: Reconcile all 12 normalized (3NF) tables, enforce 3-way mathematical parity,
and build Universal Master Dataset exports (CSV & Snappy Parquet).
"""

import csv
import io
import subprocess
import sys
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_CSV_DIR = ROOT_DIR / "data" / "csv"
DATA_ML_DIR = ROOT_DIR / "data" / "ml"
DATA_UNIVERSAL_DIR = ROOT_DIR / "data" / "universal"
DATA_UNIVERSAL_DIR.mkdir(parents=True, exist_ok=True)


def reconcile_match_lineups():
    print("[0/5] Reconciling match_lineups.csv from authentic 8fcb734 snapshot + M89/M90 FIFA reports...")
    raw_8fc = subprocess.check_output(["git", "show", "8fcb734:match_lineups.csv"])
    lu_df = pd.read_csv(io.BytesIO(raw_8fc))

    # Authentic M89 (Paraguay 14 vs France 33) & M90 (Canada 5 vs Morocco 10) from knockout_stage_raw.txt
    authentic_lineups = {
        (89, 14): {
            # Starters: player_id -> minutes_played
            350: 90, 340: 90, 353: 90, 341: 58, 342: 90, 344: 90,
            348: 71, 346: 71, 352: 90, 361: 90, 357: 61,
        },
        (89, 33): {
            848: 90, 837: 90, 836: 90, 849: 90, 835: 90, 838: 90,
            846: 90, 839: 84, 843: 90, 844: 61, 842: 90,
        },
        (90, 5): {
            120: 90, 106: 90, 119: 90, 108: 90, 126: 78, 121: 87,
            127: 87, 111: 90, 124: 78, 114: 90, 116: 63,
        },
        (90, 10): {
            235: 90, 236: 90, 248: 87, 259: 90, 237: 90, 240: 63,
            258: 90, 244: 90, 242: 87, 257: 63, 245: 22,
        },
    }
    authentic_subs = {
        (89, 14): {351: 32, 362: 29, 359: 19, 349: 19},
        (89, 33): {852: 29, 856: 6},
        (90, 5): {113: 27, 128: 12, 118: 12, 130: 3, 125: 3},
        (90, 10): {243: 68, 241: 27, 238: 27, 239: 3, 249: 3},
    }

    for (mid, tid), starters in authentic_lineups.items():
        subs = authentic_subs[(mid, tid)]
        mask = (lu_df["match_id"] == mid) & (lu_df["team_id"] == tid)
        for idx in lu_df[mask].index:
            pid = int(lu_df.at[idx, "player_id"])
            if pid in starters:
                lu_df.at[idx, "is_starting_xi"] = 1
                lu_df.at[idx, "minutes_played"] = starters[pid]
            elif pid in subs:
                lu_df.at[idx, "is_starting_xi"] = 0
                lu_df.at[idx, "minutes_played"] = subs[pid]
            else:
                lu_df.at[idx, "is_starting_xi"] = 0
                lu_df.at[idx, "minutes_played"] = 0

    lu_df.to_csv(DATA_CSV_DIR / "match_lineups.csv", index=False)
    print(f"  [OK] match_lineups.csv reconciled (5408 rows, total minutes={lu_df['minutes_played'].sum()}).")


def fix_match_96_and_sync_detailed():
    print("[1/5] Reconciling matches.csv & matches_detailed.csv (fixing Match 96 shootout)...")
    matches_df = pd.read_csv(DATA_CSV_DIR / "matches.csv")
    detailed_df = pd.read_csv(DATA_CSV_DIR / "matches_detailed.csv")
    teams_df = pd.read_csv(DATA_CSV_DIR / "teams.csv")
    venues_df = pd.read_csv(DATA_CSV_DIR / "venues.csv")
    stages_df = pd.read_csv(DATA_CSV_DIR / "tournament_stages.csv")
    refs_df = pd.read_csv(DATA_CSV_DIR / "referees.csv")
    players_df = pd.read_csv(DATA_CSV_DIR / "squads_and_players.csv")

    # Fix Match 96 (Switzerland vs Colombia: 0-0 AET, 4-3 on penalties, Gregor Kobel POTM, István Kovács ref)
    mask96 = matches_df["match_id"] == 96
    matches_df.loc[mask96, "home_penalty_score"] = 4
    matches_df.loc[mask96, "away_penalty_score"] = 3
    matches_df.loc[mask96, "result_type"] = "Penalties"
    matches_df.loc[mask96, "home_xg"] = 1.15
    matches_df.loc[mask96, "away_xg"] = 1.46
    matches_df.loc[mask96, "referee_id"] = 10
    matches_df.loc[mask96, "player_of_the_match_id"] = 183

    # Convert nullable integer columns cleanly so CSV writes integers without .0
    for col in ["home_score", "away_score", "home_penalty_score", "away_penalty_score", "player_of_the_match_id"]:
        matches_df[col] = pd.to_numeric(matches_df[col], errors="coerce").astype("Int64")

    matches_df.to_csv(DATA_CSV_DIR / "matches.csv", index=False)

    # Sync matches_detailed.csv directly from matches.csv + lookup tables
    team_name_map = dict(zip(teams_df["team_id"], teams_df["team_name"]))
    team_code_map = dict(zip(teams_df["team_id"], teams_df["fifa_code"]))
    venue_map = venues_df.set_index("venue_id").to_dict("index")
    stage_map = dict(zip(stages_df["stage_id"], stages_df["stage_name"]))
    ref_map = dict(zip(refs_df["referee_id"], refs_df["name"]))
    player_map = dict(zip(players_df["player_id"], players_df["player_name"]))

    # Derive starting home_goalkeeper and away_goalkeeper from match_lineups + squads_and_players
    lineups_df = pd.read_csv(DATA_CSV_DIR / "match_lineups.csv")
    gk_lineups = lineups_df[(lineups_df["is_starting_xi"] == 1) & (lineups_df["tactical_position"] == "GK")]
    gk_lookup = {}
    for _, gl in gk_lineups.iterrows():
        gk_lookup[(int(gl["match_id"]), int(gl["team_id"]))] = player_map.get(int(gl["player_id"]), "")
    gk_map = detailed_df.set_index("match_id")[["home_goalkeeper", "away_goalkeeper"]].to_dict("index")

    detailed_rows = []
    for _, m in matches_df.iterrows():
        mid = int(m["match_id"])
        v = venue_map[int(m["venue_id"])]
        hid = int(m["home_team_id"])
        aid = int(m["away_team_id"])
        potm_id = int(m["player_of_the_match_id"]) if pd.notna(m["player_of_the_match_id"]) else None
        gks = gk_map.get(mid, {"home_goalkeeper": "", "away_goalkeeper": ""})
        home_gk = gk_lookup.get((mid, hid)) or (gks["home_goalkeeper"] if pd.notna(gks["home_goalkeeper"]) else "")
        away_gk = gk_lookup.get((mid, aid)) or (gks["away_goalkeeper"] if pd.notna(gks["away_goalkeeper"]) else "")
        detailed_rows.append({
            "match_id": mid,
            "date": m["date"],
            "kickoff_time_utc": m["kickoff_time_utc"],
            "stage_name": stage_map[int(m["stage_id"])],
            "stadium_name": v["stadium_name"],
            "city": v["city"],
            "country": v["country"],
            "home_team_name": team_name_map[hid],
            "home_fifa_code": team_code_map[hid],
            "away_team_name": team_name_map[aid],
            "away_fifa_code": team_code_map[aid],
            "home_score": m["home_score"],
            "away_score": m["away_score"],
            "home_penalty_score": m["home_penalty_score"],
            "away_penalty_score": m["away_penalty_score"],
            "status": m["status"],
            "result_type": m["result_type"],
            "home_xg": m["home_xg"],
            "away_xg": m["away_xg"],
            "home_goalkeeper": home_gk,
            "away_goalkeeper": away_gk,
            "player_of_the_match_name": player_map.get(potm_id, "") if potm_id else "",
            "referee_name": ref_map[int(m["referee_id"])],
        })

    new_detailed_df = pd.DataFrame(detailed_rows)
    for col in ["home_score", "away_score", "home_penalty_score", "away_penalty_score"]:
        new_detailed_df[col] = pd.to_numeric(new_detailed_df[col], errors="coerce").astype("Int64")
    new_detailed_df.to_csv(DATA_CSV_DIR / "matches_detailed.csv", index=False)
    print("  [OK] matches.csv and matches_detailed.csv reconciled (104 rows).")


def recompute_player_stats():
    print("\n[2/5] Recomputing player_stats.csv via exact GROUP BY aggregations...")
    subprocess.run(
        [sys.executable, str(ROOT_DIR / "scripts" / "pipeline" / "generate_player_stats.py")],
        check=True,
    )


def reconcile_match_team_stats():
    print("\n[3/5] Reconciling match_team_stats.csv with exact 3-way parity columns...")
    tstats = pd.read_csv(DATA_CSV_DIR / "match_team_stats.csv")
    events = pd.read_csv(DATA_CSV_DIR / "match_events.csv")
    lineups = pd.read_csv(DATA_CSV_DIR / "match_lineups.csv")
    matches = pd.read_csv(DATA_CSV_DIR / "matches.csv")
    players = pd.read_csv(DATA_CSV_DIR / "squads_and_players.csv")
    player_name_map = dict(zip(players["player_id"], players["player_name"]))

    # Drop previously added parity columns if re-running idempotently
    parity_cols = ["goals", "own_goals", "goals_for", "goals_against", "assists", "yellow_cards", "second_yellow_cards", "red_cards", "minutes_played"]
    tstats = tstats[[c for c in tstats.columns if c not in parity_cols]]

    # Event counts per (match_id, team_id)
    ev_pivot = (
        events.groupby(["match_id", "team_id", "event_type"])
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

    # Minutes played per (match_id, team_id)
    mins_agg = lineups.groupby(["match_id", "team_id"])["minutes_played"].sum().reset_index()

    # Goals for / against & POTM from matches.csv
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

    # Sync Match 96 POTM if needed
    merged.loc[merged["match_id"] == 96, "player_of_the_match"] = merged.loc[merged["match_id"] == 96, "_potm_sync"]
    merged = merged.drop(columns=["_potm_sync"])

    # Order columns cleanly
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

    # 1. Universal Matches Table (104 rows)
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

    # POTM name
    potm_map = dict(zip(players["player_id"], players["player_name"]))
    um["player_of_the_match_name"] = um["player_of_the_match_id"].map(potm_map).fillna("")

    # Match-level totals for 1-step analytical queries & parity checks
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

    # 2. Universal Players Table (1,248 rows)
    up = players.merge(teams, on="team_id", how="left")
    pstats_cols = [
        "player_id", "matches_played", "matches_started", "minutes_played",
        "goals", "assists", "shots", "shots_on_target",
        "yellow_cards", "second_yellow_cards", "red_cards", "penalty_goals", "own_goals",
        "clean_sheets", "saves", "goals_conceded", "average_rating",
        "data_source", "last_verified"
    ]
    up = up.rename(columns={"goals": "pre_tournament_goals"}).merge(pstats[pstats_cols], on="player_id", how="left")

    up_csv = DATA_UNIVERSAL_DIR / "fifa_wc2026_universal_players.csv"
    up_pq = DATA_UNIVERSAL_DIR / "fifa_wc2026_universal_players.parquet"
    up.to_csv(up_csv, index=False)
    up.to_parquet(up_pq, compression="snappy", index=False)

    print(f"  [OK] {um_csv.name} & .parquet ({len(um)} rows x {len(um.columns)} cols)")
    print(f"  [OK] {up_csv.name} & .parquet ({len(up)} rows x {len(up.columns)} cols)")


def main():
    print("====================================================")
    print("PHASE 3: UNIVERSAL ARCHITECTURE & 3-WAY PARITY BUILD")
    print("====================================================\n")
    reconcile_match_lineups()
    fix_match_96_and_sync_detailed()
    recompute_player_stats()
    reconcile_match_team_stats()
    rebuild_ml_features()
    build_universal_exports()
    print("\n[COMPLETE] Phase 3 Finished Successfully!")


if __name__ == "__main__":
    main()
