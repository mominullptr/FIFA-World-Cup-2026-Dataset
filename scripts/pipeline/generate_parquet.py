import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_CSV_DIR = ROOT_DIR / "data" / "csv"
DATA_ML_DIR = ROOT_DIR / "data" / "ml"
DATA_PARQUET_DIR = ROOT_DIR / "data" / "parquet"
DATA_PARQUET_DIR.mkdir(parents=True, exist_ok=True)

csv_files = [
    "teams.csv",
    "venues.csv",
    "tournament_stages.csv",
    "referees.csv",
    "matches.csv",
    "squads_and_players.csv",
    "match_events.csv",
    "match_lineups.csv",
    "match_team_stats.csv",
    "player_stats.csv",
    "matches_detailed.csv",
    "match_prediction_features.csv",
    "match_prediction_features_X.csv",
    "match_prediction_targets_y.csv"
]

print("====================================================")
print("FIFA World Cup 2026 - Snappy Parquet Dataset Builder")
print("====================================================\n")

try:
    import duckdb
    use_duckdb = True
    con = duckdb.connect()
except ImportError:
    use_duckdb = False
    import pandas as pd

for csv_name in csv_files:
    if (DATA_CSV_DIR / csv_name).exists():
        csv_file_path = DATA_CSV_DIR / csv_name
    elif (DATA_ML_DIR / csv_name).exists():
        csv_file_path = DATA_ML_DIR / csv_name
    else:
        csv_file_path = ROOT_DIR / csv_name

    table_name = os.path.splitext(csv_name)[0]
    out_parquet = DATA_PARQUET_DIR / f"{table_name}.parquet"
    
    if csv_file_path.exists():
        if use_duckdb:
            clean_csv = str(csv_file_path).replace("\\", "/")
            clean_out = str(out_parquet).replace("\\", "/")
            query = f"""
                COPY (SELECT * FROM read_csv_auto('{clean_csv}', header=True))
                TO '{clean_out}' (FORMAT PARQUET, COMPRESSION SNAPPY);
            """
            con.execute(query)
            count_query = f"SELECT count(*) FROM read_parquet('{clean_out}')"
            row_count = con.execute(count_query).fetchone()[0]
        else:
            df = pd.read_csv(csv_file_path)
            df.to_parquet(out_parquet, compression="snappy", index=False)
            row_count = len(df)
            
        size_bytes = os.path.getsize(out_parquet)
        print(f"  [OK] {csv_name:32s} -> {table_name}.parquet ({row_count:5d} rows, {size_bytes:7,d} bytes, Snappy)")
    else:
        print(f"  [FAIL] Missing CSV: {csv_name}")

if use_duckdb:
    con.close()
print(f"\n[SUCCESS] All Parquet files successfully generated in: {DATA_PARQUET_DIR}")
