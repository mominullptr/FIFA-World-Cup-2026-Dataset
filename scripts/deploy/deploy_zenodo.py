import os
import sys
import shutil
import zipfile
import requests
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
zenodo_dist_dir = str(ROOT_DIR / "zenodo_dist")
DATA_CSV_DIR = ROOT_DIR / "data" / "csv"
DATA_ML_DIR = ROOT_DIR / "data" / "ml"
DATA_SQLITE_DIR = ROOT_DIR / "data" / "sqlite"
DATA_PARQUET_DIR = ROOT_DIR / "data" / "parquet"
DATA_UNIVERSAL_DIR = ROOT_DIR / "data" / "universal"

RECORD_ID = "21596282"
BASE_URL = "https://zenodo.org/api"


def prepare_distribution():
    """Gathers ONLY data files into a clean zenodo_dist directory."""
    if os.path.exists(zenodo_dist_dir):
        shutil.rmtree(zenodo_dist_dir)
    os.makedirs(zenodo_dist_dir, exist_ok=True)

    # 1. SQLite database
    sqlite_src = DATA_SQLITE_DIR / "sqlite_fifa_world_cup_2026.db"
    if sqlite_src.exists():
        shutil.copy2(str(sqlite_src), os.path.join(zenodo_dist_dir, "sqlite_fifa_world_cup_2026.db"))

    # 2. Core CSV + ML CSV files
    csv_files = [
        "teams.csv", "venues.csv", "tournament_stages.csv", "referees.csv",
        "matches.csv", "squads_and_players.csv", "match_events.csv",
        "match_lineups.csv", "match_team_stats.csv", "player_stats.csv",
        "matches_detailed.csv", "match_prediction_features.csv",
        "match_prediction_features_X.csv", "match_prediction_targets_y.csv",
    ]
    for f in csv_files:
        if (DATA_CSV_DIR / f).exists():
            shutil.copy2(str(DATA_CSV_DIR / f), os.path.join(zenodo_dist_dir, f))
        elif (DATA_ML_DIR / f).exists():
            shutil.copy2(str(DATA_ML_DIR / f), os.path.join(zenodo_dist_dir, f))

    # 3. Universal CSV & Parquet exports
    for f in [
        "fifa_wc2026_universal_matches.csv",
        "fifa_wc2026_universal_matches.parquet",
        "fifa_wc2026_universal_players.csv",
        "fifa_wc2026_universal_players.parquet",
    ]:
        src = DATA_UNIVERSAL_DIR / f
        if src.exists():
            shutil.copy2(str(src), os.path.join(zenodo_dist_dir, f))

    # 4. Parquet zip + individual parquet files
    parquet_dir = str(DATA_PARQUET_DIR)
    zip_path = os.path.join(zenodo_dist_dir, "fifa_world_cup_2026_parquet_snappy.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        for f in sorted(os.listdir(parquet_dir)):
            if f.endswith(".parquet"):
                full_p = os.path.join(parquet_dir, f)
                zipf.write(full_p, arcname=f)
                shutil.copy2(full_p, os.path.join(zenodo_dist_dir, f))

    print(f"[OK] Zenodo data-only distribution prepared at: {zenodo_dist_dir}")
    print(f"Total data files prepared for Zenodo: {len(os.listdir(zenodo_dist_dir))}")


def upload_to_zenodo(token):
    headers = {"Authorization": f"Bearer {token}"}

    print(f"Creating a new version draft for Zenodo Record #{RECORD_ID}...")
    r = requests.post(f"{BASE_URL}/deposit/depositions/{RECORD_ID}/actions/newversion", headers=headers)
    if r.status_code != 201:
        print(f"[FAIL] Could not create new version: HTTP {r.status_code} -> {r.text}")
        return False

    new_data = r.json()
    new_dep_url = new_data["links"]["latest_draft"]
    new_dep_id = new_dep_url.split("/")[-1]

    dep_res = requests.get(f"{BASE_URL}/deposit/depositions/{new_dep_id}", headers=headers)
    dep_json = dep_res.json()
    bucket_url = dep_json["links"]["bucket"]
    print(f"[OK] Created draft version ID: {new_dep_id}")
    print(f"Uploading files to bucket: {bucket_url} ...")

    for filename in sorted(os.listdir(zenodo_dist_dir)):
        filepath = os.path.join(zenodo_dist_dir, filename)
        if os.path.isfile(filepath):
            print(f"  -> Uploading {filename} ({os.path.getsize(filepath):,} bytes)...")
            with open(filepath, "rb") as fp:
                up_res = requests.put(f"{bucket_url}/{filename}", data=fp, headers=headers)
                if up_res.status_code not in (200, 201):
                    print(f"     [WARNING] Upload issue on {filename}: HTTP {up_res.status_code}")
                else:
                    print("     [OK] Uploaded.")

    print(f"\n[SUCCESS] All data files uploaded to Zenodo draft ID: {new_dep_id}")
    print(f"View and publish your deposit at: https://zenodo.org/uploads/{new_dep_id}")
    return True


if __name__ == "__main__":
    prepare_distribution()
    token = os.environ.get("ZENODO_TOKEN")
    if len(sys.argv) > 1:
        token = sys.argv[1]

    if token:
        upload_to_zenodo(token)
    else:
        print("\nNote: ZENODO_TOKEN not detected in arguments or environment.")
        print("To upload automatically via API:")
        print("  python scripts/deploy/deploy_zenodo.py <YOUR_ZENODO_PERSONAL_ACCESS_TOKEN>")
        print(f"Or drag-and-drop the files from '{zenodo_dist_dir}' directly on Zenodo via the 'New version' button.")
