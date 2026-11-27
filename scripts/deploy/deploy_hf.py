import os
import shutil
import sys
from pathlib import Path
from huggingface_hub import HfApi

ROOT_DIR = Path(__file__).resolve().parents[2]
DIST_DIR = ROOT_DIR / "hf_dist"

DATA_DIRS_AND_FILES = [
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
    ROOT_DIR / "data" / "universal" / "fifa_wc2026_universal_matches.parquet",
    ROOT_DIR / "data" / "universal" / "fifa_wc2026_universal_players.csv",
    ROOT_DIR / "data" / "universal" / "fifa_wc2026_universal_players.parquet",
    ROOT_DIR / "data" / "sqlite" / "sqlite_fifa_world_cup_2026.db",
]


def main():
    print("====================================================")
    print("FIFA World Cup 2026 v2.0 - Deploying Data to Hugging Face")
    print("====================================================\n")

    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    for src in DATA_DIRS_AND_FILES:
        if not src.exists():
            print(f"  [ERROR] Missing required data file: {src}")
            sys.exit(1)
        shutil.copy2(src, DIST_DIR / src.name)
        print(f"  [OK] Copied data: {src.name}")

    # Copy all Snappy Parquet files directly into root of hf_dist
    parquet_dir = ROOT_DIR / "data" / "parquet"
    for pq in sorted(parquet_dir.glob("*.parquet")):
        shutil.copy2(pq, DIST_DIR / pq.name)
        print(f"  [OK] Copied parquet: {pq.name}")

    # Add Hugging Face Dataset Card README.md
    readme_src = ROOT_DIR / "README.md"
    if readme_src.exists():
        content = readme_src.read_text(encoding="utf-8")
        frontmatter = (
            "---\n"
            "title: FIFA World Cup 2026 Dataset - v2.0\n"
            "emoji: ⚽\n"
            "colorFrom: blue\n"
            "colorTo: green\n"
            "license: cc0-1.0\n"
            "---\n\n"
        )
        if not content.strip().startswith("---"):
            content = frontmatter + content
        (DIST_DIR / "README.md").write_text(content, encoding="utf-8")
        print("  [OK] Added YAML frontmatter and copied README.md")

    message = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Release v2.0: full ground-truth reconciliation and 5-way parity"

    token = os.environ.get("HF_TOKEN")
    repo_id = os.environ.get("HF_REPO_ID")
    api = HfApi(token=token)

    try:
        if not repo_id:
            username = api.whoami()["name"]
            repo_id = f"{username}/fifa-world-cup-2026-dataset"
    except Exception:
        if not repo_id:
            repo_id = "Mominullptr/fifa-world-cup-2026-dataset"

    print(f"\nTarget Repository: {repo_id}")
    try:
        api.upload_folder(
            folder_path=str(DIST_DIR),
            repo_id=repo_id,
            repo_type="dataset",
            commit_message=message,
            delete_patterns="*",
        )
        print(f"\n[SUCCESS] Hugging Face updated: https://huggingface.co/datasets/{repo_id}")
    except Exception as e:
        print(f"\n[ERROR] Failed to deploy to Hugging Face: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
