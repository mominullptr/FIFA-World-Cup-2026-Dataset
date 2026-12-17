import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import pandas as pd
import requests

ROOT = Path(r"c:\Users\ASUS\.gemini\antigravity\scratch\fifa-wc2026-dataset")
CSV = ROOT / "data" / "csv"
WIKI = ROOT / "data" / "internet_audit_cache" / "wikipedia"
FIFA_DIR = ROOT / "data" / "internet_audit_cache" / "fifa"
LIVE_DIR = FIFA_DIR / "live"
TL_DIR = FIFA_DIR / "timelines"
PDF_DIR = FIFA_DIR / "pdfs"

for d in (LIVE_DIR, TL_DIR, PDF_DIR):
    d.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

FIFA_TEAM_MAP = {
    "MEX": 1, "RSA": 2, "KOR": 3, "CZE": 4, "CAN": 5, "BIH": 6, "QAT": 7, "SUI": 8,
    "BRA": 9, "MAR": 10, "HAI": 11, "SCO": 12, "USA": 13, "PAR": 14, "AUS": 15, "TUR": 16,
    "GER": 17, "CUW": 18, "CIV": 19, "ECU": 20, "NED": 21, "JPN": 22, "SWE": 23, "TUN": 24,
    "BEL": 25, "EGY": 26, "IRN": 27, "NZL": 28, "ESP": 29, "CPV": 30, "KSA": 31, "URU": 32,
    "FRA": 33, "SEN": 34, "IRQ": 35, "NOR": 36, "ARG": 37, "ALG": 38, "AUT": 39, "JOR": 40,
    "POR": 41, "COD": 42, "UZB": 43, "COL": 44, "ENG": 45, "CRO": 46, "GHA": 47, "PAN": 48,
}
NAME_TO_ID = {
    "Mexico": 1, "South Africa": 2, "South Korea": 3, "Czech Republic": 4, "Czechia": 4,
    "Canada": 5, "Bosnia and Herzegovina": 6, "Qatar": 7, "Switzerland": 8,
    "Brazil": 9, "Morocco": 10, "Haiti": 11, "Scotland": 12,
    "United States": 13, "USA": 13, "Paraguay": 14, "Australia": 15, "Turkey": 16, "Türkiye": 16,
    "Germany": 17, "Curaçao": 18, "Ivory Coast": 19, "Côte d'Ivoire": 19, "Ecuador": 20,
    "Netherlands": 21, "Japan": 22, "Sweden": 23, "Tunisia": 24,
    "Belgium": 25, "Egypt": 26, "Iran": 27, "IR Iran": 27, "New Zealand": 28,
    "Spain": 29, "Cape Verde": 30, "Cabo Verde": 30, "Saudi Arabia": 31, "Uruguay": 32,
    "France": 33, "Senegal": 34, "Iraq": 35, "Norway": 36,
    "Argentina": 37, "Algeria": 38, "Austria": 39, "Jordan": 40,
    "Portugal": 41, "DR Congo": 42, "Congo DR": 42, "Uzbekistan": 43, "Colombia": 44,
    "England": 45, "Croatia": 46, "Ghana": 47, "Panama": 48,
}


def fetch_with_retry(url, path, is_json=True):
    if path.exists() and path.stat().st_size > 100:
        return "cached"
    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=20)
            if r.status_code == 200 and len(r.content) > 100:
                if is_json:
                    data = r.json()
                    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                else:
                    path.write_bytes(r.content)
                return "fetched"
            time.sleep(1.5 * (attempt + 1))
        except Exception:
            time.sleep(1.5 * (attempt + 1))
    return f"failed:{url}"


def main():
    matches = pd.read_csv(CSV / "matches.csv")
    cal_path = FIFA_DIR / "calendar_matches.json"
    cal = json.loads(cal_path.read_text(encoding="utf-8"))["Results"]

    # Map dataset match_id -> FIFA IdMatch & IdStage
    id_map = {}
    for fm in cal:
        hc = fm["Home"]["IdCountry"]
        ac = fm["Away"]["IdCountry"]
        ht = FIFA_TEAM_MAP[hc]
        at = FIFA_TEAM_MAP[ac]
        hs = fm["Home"]["Score"]
        aws = fm["Away"]["Score"]
        cand = matches[(matches["home_team_id"] == ht) & (matches["away_team_id"] == at)]
        flipped = False
        if cand.empty:
            cand = matches[(matches["home_team_id"] == at) & (matches["away_team_id"] == ht)]
            flipped = True
        if len(cand) > 1:
            c2 = cand[(cand["home_score"] == (aws if flipped else hs)) & (cand["away_score"] == (hs if flipped else aws))]
            row = c2.iloc[0] if not c2.empty else cand.iloc[0]
        else:
            row = cand.iloc[0]
        mid = int(row["match_id"])
        id_map[mid] = {
            "match_id": mid,
            "IdMatch": fm["IdMatch"],
            "IdStage": fm["IdStage"],
            "MatchNumber": fm["MatchNumber"],
            "flipped_in_ds": flipped,
            "fifa_home": hc,
            "fifa_away": ac,
        }

    # Map dataset match_id -> FullTimeMatchReport PDF URL from Wikipedia cache
    files = [f"2026_FIFA_World_Cup_Group_{chr(c)}.wikitext" for c in range(ord("A"), ord("M"))]
    files += ["2026_FIFA_World_Cup_round_of_32.wikitext", "2026_FIFA_World_Cup_knockout_stage.wikitext", "2026_FIFA_World_Cup_final.wikitext"]
    for fname in files:
        text = (WIKI / fname).read_text(encoding="utf-8")
        sections = re.split(r"\n(={2,4})([^=\n]+)\1\n", text)
        for i in range(1, len(sections), 3):
            title = sections[i + 1].strip()
            body = sections[i + 2]
            if "football box" not in body.lower():
                continue
            m1 = re.search(r"\|team1\s*=\s*\{\{[^}]*?\|([A-Z]{3})\}\}", body)
            m2 = re.search(r"\|team2\s*=\s*\{\{[^}]*?\|([A-Z]{3})\}\}", body)
            t1 = FIFA_TEAM_MAP.get(m1.group(1)) if m1 else None
            t2 = FIFA_TEAM_MAP.get(m2.group(1)) if m2 else None
            if (not t1 or not t2) and " vs " in title:
                p1, p2 = [x.strip() for x in title.split(" vs ", 1)]
                t1 = t1 or NAME_TO_ID.get(p1)
                t2 = t2 or NAME_TO_ID.get(p2)
            sc_m = re.search(r"\|score\s*=\s*(?:\{\{score link\|[^|]+\|)?([0-9]+)[–-]([0-9]+)", body)
            s1, s2 = (int(sc_m.group(1)), int(sc_m.group(2))) if sc_m else (None, None)
            cand = matches[(matches["home_team_id"] == t1) & (matches["away_team_id"] == t2)]
            flipped = False
            if cand.empty:
                cand = matches[(matches["home_team_id"] == t2) & (matches["away_team_id"] == t1)]
                flipped = True
            if len(cand) > 1:
                c2 = cand[(cand["home_score"] == (s2 if flipped else s1)) & (cand["away_score"] == (s1 if flipped else s2))]
                row = c2.iloc[0] if not c2.empty else cand.iloc[0]
            else:
                row = cand.iloc[0]
            mid = int(row["match_id"])
            pdf_m = re.search(r"https://fdp\.fifa\.org/assetspublic/ce281/r\d+/pdf/FullTimeMatchReport-English\.pdf", body)
            if pdf_m and mid in id_map:
                id_map[mid]["pdf_url"] = pdf_m.group(0)

    (FIFA_DIR / "match_id_map.json").write_text(json.dumps(id_map, indent=2), encoding="utf-8")
    print(f"Mapped {len(id_map)} / 104 matches (PDF URLs: {sum(1 for v in id_map.values() if 'pdf_url' in v)}).")

    tasks = []
    for mid, info in sorted(id_map.items()):
        id_m = info["IdMatch"]
        id_s = info["IdStage"]
        tasks.append((mid, "live", f"https://api.fifa.com/api/v3/live/football/17/285023/{id_s}/{id_m}?language=en", LIVE_DIR / f"M{mid:03d}_{id_m}.json", True))
        tasks.append((mid, "tl", f"https://api.fifa.com/api/v3/timelines/17/285023/{id_s}/{id_m}?language=en", TL_DIR / f"M{mid:03d}_{id_m}.json", True))
        if "pdf_url" in info:
            tasks.append((mid, "pdf", info["pdf_url"], PDF_DIR / f"M{mid:03d}_{id_m}.pdf", False))

    print(f"Executing {len(tasks)} download/cache checks...")
    results = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(fetch_with_retry, url, path, is_j): (mid, kind) for mid, kind, url, path, is_j in tasks}
        for fut in as_completed(futs):
            mid, kind = futs[fut]
            res = fut.result()
            results.append((mid, kind, res))

    failed = [r for r in results if r[2].startswith("failed")]
    fetched = sum(1 for r in results if r[2] == "fetched")
    cached = sum(1 for r in results if r[2] == "cached")
    print(f"Done! Fetched={fetched}, Cached={cached}, Failed={len(failed)}")
    for f in failed:
        print("  FAILED:", f)


if __name__ == "__main__":
    main()
