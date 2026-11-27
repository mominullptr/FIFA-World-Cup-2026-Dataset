import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
DEPLOY_DIR = Path(__file__).resolve().parent
DIST_DIR = ROOT_DIR / "kaggle_dist"

DATA_FILES = [
    ROOT_DIR / "data" / "csv" / "teams.csv",
    ROOT_DIR / "data" / "csv" / "venues.csv",
    ROOT_DIR / "data" / "csv" / "tournament_stages.csv",
    ROOT_DIR / "data" / "csv" / "referees.csv",
    ROOT_DIR / "data" / "csv" / "matches.csv",
    ROOT_DIR / "data" / "csv" / "matches_detailed.csv",
    ROOT_DIR / "data" / "csv" / "squads_and_players.csv",
    ROOT_DIR / "data" / "csv" / "match_events.csv",
    ROOT_DIR / "data" / "csv" / "match_team_stats.csv",
    ROOT_DIR / "data" / "csv" / "match_lineups.csv",
    ROOT_DIR / "data" / "csv" / "player_stats.csv",
    ROOT_DIR / "data" / "ml" / "match_prediction_features.csv",
    ROOT_DIR / "data" / "ml" / "match_prediction_features_X.csv",
    ROOT_DIR / "data" / "ml" / "match_prediction_targets_y.csv",
    ROOT_DIR / "data" / "universal" / "fifa_wc2026_universal_matches.csv",
    ROOT_DIR / "data" / "universal" / "fifa_wc2026_universal_players.csv",
    ROOT_DIR / "data" / "sqlite" / "sqlite_fifa_world_cup_2026.db",
]


def main():
    print("====================================================")
    print("FIFA World Cup 2026 v2.0 - Deploying Data to Kaggle")
    print("====================================================\n")

    meta_src = DEPLOY_DIR / "dataset-metadata.json"
    if not meta_src.exists():
        print(f"[ERROR] Missing {meta_src}")
        sys.exit(1)

    with open(meta_src, "r", encoding="utf-8") as f:
        meta = json.load(f)

    readme_path = ROOT_DIR / "README.md"
    if readme_path.exists():
        meta["description"] = readme_path.read_text(encoding="utf-8")

    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    with open(DIST_DIR / "dataset-metadata.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print("  [OK] Prepared dataset-metadata.json")

    for src in DATA_FILES:
        if not src.exists():
            print(f"  [ERROR] Missing required data file: {src}")
            sys.exit(1)
        shutil.copy2(src, DIST_DIR / src.name)
        print(f"  [OK] Copied data: {src.name}")

    message = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Release v2.0: full ground-truth reconciliation and 5-way parity"

    dataset_id = "mominullptr/fifa-world-cup-2026-dataset"
    kaggle_bin = shutil.which("kaggle") or "kaggle"
    meta_cmd = [kaggle_bin, "datasets", "metadata", "-p", str(DIST_DIR), "--update", dataset_id]
    kaggle_cmd = [kaggle_bin, "datasets", "version", "-p", str(DIST_DIR), "-m", message]

    print(f"\nRunning Kaggle Metadata Update: {' '.join(meta_cmd)}")
    try:
        meta_res = subprocess.run(meta_cmd, check=True, capture_output=True, text=True)
        print(meta_res.stdout)
        if meta_res.stderr:
            print(meta_res.stderr)
    except subprocess.CalledProcessError as e:
        print(f"[WARNING] Metadata update warning: {e.stdout}\n{e.stderr}")

    print(f"\nRunning Kaggle Version Upload: {' '.join(kaggle_cmd)}")
    try:
        res = subprocess.run(kaggle_cmd, check=True, capture_output=True, text=True)
        print(res.stdout)
        if res.stderr:
            print(res.stderr)
        print(f"\n[SUCCESS] Kaggle updated: https://www.kaggle.com/datasets/{dataset_id}")
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] Kaggle Version CLI failed:\n{e.stdout}\n{e.stderr}")
        sys.exit(1)


if __name__ == "__main__":
    main()
