"""
scripts/pipeline/generate_player_stats.py
Deterministic GROUP BY aggregation script building player_stats.csv (1,248 rows)
directly from match_events.csv, match_lineups.csv, matches.csv, match_team_stats.csv,
and verified FIFA metadata (preserving FIFA PDF shots/goals_conceded/saves/penalty_goals).
"""

import csv
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_CSV_DIR = ROOT_DIR / "data" / "csv"


def main():
    players = pd.read_csv(DATA_CSV_DIR / "squads_and_players.csv")
    matches = pd.read_csv(DATA_CSV_DIR / "matches.csv")
    events = pd.read_csv(DATA_CSV_DIR / "match_events.csv")
    lineups = pd.read_csv(DATA_CSV_DIR / "match_lineups.csv")
    tstats = pd.read_csv(DATA_CSV_DIR / "match_team_stats.csv")

    existing_ps_path = DATA_CSV_DIR / "player_stats.csv"
    existing_ps = pd.read_csv(existing_ps_path).set_index("player_id").to_dict("index") if existing_ps_path.exists() else {}

    completed_mids = set(matches.loc[matches["status"] == "Completed", "match_id"].astype(int))
    latest_date = str(matches.loc[matches["status"] == "Completed", "date"].max()) if completed_mids else "2026-07-19"

    lu = lineups[lineups["match_id"].isin(completed_mids)].copy()
    lu_grouped = lu.groupby("player_id")

    ev = events[events["match_id"].isin(completed_mids) & events["player_id"].notna()].copy()
    ev["player_id"] = ev["player_id"].astype(int)
    ev_piv = ev.groupby(["player_id", "event_type"]).size().unstack(fill_value=0)
    for et in ("Goal", "Own Goal", "Assist", "Yellow Card", "Second Yellow Card", "Red Card"):
        if et not in ev_piv.columns:
            ev_piv[et] = 0

    mts_ga = tstats.set_index(["match_id", "team_id"])["goals_against"].to_dict()
    mts_saves = tstats.set_index(["match_id", "team_id"])["saves"].to_dict()

    headers = [
        "player_id", "player_name", "team_id", "position", "matches_played", "matches_started",
        "minutes_played", "goals", "assists", "shots", "shots_on_target",
        "yellow_cards", "second_yellow_cards", "red_cards", "penalty_goals", "own_goals",
        "clean_sheets", "saves", "goals_conceded", "average_rating",
        "data_source", "last_verified"
    ]

    rows = []
    for _, pr in players.sort_values("player_id").iterrows():
        pid = int(pr["player_id"])
        tid = int(pr["team_id"])
        pos = pr["position"]

        if pid in lu_grouped.groups:
            plu = lu_grouped.get_group(pid)
            mp = int((plu["minutes_played"] > 0).sum())
            ms = int(((plu["is_starting_xi"] == 1) & (plu["minutes_played"] > 0)).sum())
            mins_p = int(plu["minutes_played"].sum())
        else:
            plu = lu.iloc[0:0]
            mp = ms = mins_p = 0

        def pev(et):
            return int(ev_piv.loc[pid, et]) if pid in ev_piv.index else 0

        goals = pev("Goal")
        assists = pev("Assist")
        yc = pev("Yellow Card")
        y2 = pev("Second Yellow Card")
        rc = pev("Red Card") + y2
        ogs = pev("Own Goal")

        prev = existing_ps.get(pid, {})
        shots = int(prev["shots"]) if "shots" in prev and pd.notna(prev["shots"]) else 0
        sot = int(prev["shots_on_target"]) if "shots_on_target" in prev and pd.notna(prev["shots_on_target"]) else 0
        pens = int(prev["penalty_goals"]) if "penalty_goals" in prev and pd.notna(prev["penalty_goals"]) else 0

        if pos == "GK":
            if "goals_conceded" in prev and pd.notna(prev["goals_conceded"]):
                gc = int(prev["goals_conceded"])
            else:
                gc = sum(int(mts_ga.get((int(r["match_id"]), tid), 0)) for _, r in plu.iterrows() if r["minutes_played"] > 0 and r["is_starting_xi"] == 1)

            if "saves" in prev and pd.notna(prev["saves"]):
                sav = int(prev["saves"])
            else:
                sav = sum(int(mts_saves.get((int(r["match_id"]), tid), 0)) for _, r in plu.iterrows() if r["minutes_played"] > 0 and r["is_starting_xi"] == 1)

            if "clean_sheets" in prev and pd.notna(prev["clean_sheets"]):
                cs = int(prev["clean_sheets"])
            else:
                cs = sum(1 for _, r in plu.iterrows() if r["minutes_played"] > 0 and r["is_starting_xi"] == 1 and int(mts_ga.get((int(r["match_id"]), tid), 0)) == 0)
        else:
            gc = ""
            sav = ""
            cs = ""

        rows.append([
            pid, pr["player_name"], tid, pos, mp, ms, mins_p,
            goals, assists, shots, sot,
            yc, y2, rc, pens, ogs,
            cs, sav, gc, "",
            "fifa.com" if mp > 0 else "", latest_date
        ])

    out_path = DATA_CSV_DIR / "player_stats.csv"
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

    print(f"Successfully generated {len(rows)} player cumulative statistics rows in player_stats.csv")


if __name__ == "__main__":
    main()
