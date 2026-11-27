"""
scripts/etl/fetch_internet_ground_truth.py
Phase 1: Live Internet Ground-Truth Harvesting via Wikipedia MediaWiki API & Web Sources.
Caches all raw wikitext/HTML responses in data/internet_audit_cache/.
"""

import json
import time
import sys
from pathlib import Path
import requests

if sys.stdout:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

ROOT_DIR = Path(__file__).resolve().parents[2]
CACHE_DIR = ROOT_DIR / "data" / "internet_audit_cache"
WIKI_DIR = CACHE_DIR / "wikipedia"
WEB_DIR = CACHE_DIR / "web"
WIKI_DIR.mkdir(parents=True, exist_ok=True)
WEB_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "FIFA-WC2026-Dataset-Auditor/2.0 (Academic Research; https://github.com/mominullptr/FIFA-World-Cup-2026-Dataset)",
    "Accept": "application/json,text/html,*/*",
}

BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

WIKI_PAGES = [
    "2026_FIFA_World_Cup",
    "2026_FIFA_World_Cup_Group_A",
    "2026_FIFA_World_Cup_Group_B",
    "2026_FIFA_World_Cup_Group_C",
    "2026_FIFA_World_Cup_Group_D",
    "2026_FIFA_World_Cup_Group_E",
    "2026_FIFA_World_Cup_Group_F",
    "2026_FIFA_World_Cup_Group_G",
    "2026_FIFA_World_Cup_Group_H",
    "2026_FIFA_World_Cup_Group_I",
    "2026_FIFA_World_Cup_Group_J",
    "2026_FIFA_World_Cup_Group_K",
    "2026_FIFA_World_Cup_Group_L",
    "2026_FIFA_World_Cup_round_of_32",
    "2026_FIFA_World_Cup_knockout_stage",
    "2026_FIFA_World_Cup_final",
    "2026_FIFA_World_Cup_statistics",
]

WEB_URLS = [
    ("fbref_wc2026", "https://fbref.com/en/comps/1/World-Cup-Stats"),
    ("fbref_schedule", "https://fbref.com/en/comps/1/schedule/World-Cup-Scores-and-Fixtures"),
    ("fifa_wc2026", "https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026"),
    ("statz_wc2026", "https://www.statz.ai/fifa-world-cup-2026-stats"),
    ("fotmob_wc2026", "https://www.fotmob.com/leagues/77/overview/world-cup"),
]


def fetch_wiki_api(page: str, delay: float = 0.5):
    out_txt = WIKI_DIR / f"{page}.wikitext"
    url = f"https://en.wikipedia.org/w/api.php?action=parse&page={page}&prop=wikitext&format=json"
    if out_txt.exists() and out_txt.stat().st_size > 200:
        return {"source": "Wikipedia API", "page": page, "url": url, "status": 200, "cached": True, "bytes": out_txt.stat().st_size}

    time.sleep(delay)
    try:
        r = requests.get(url, headers=HEADERS, timeout=20)
        if r.status_code == 200:
            data = r.json()
            if "parse" in data and "wikitext" in data["parse"]:
                wt = data["parse"]["wikitext"]["*"]
                out_txt.write_text(wt, encoding="utf-8")
                return {"source": "Wikipedia API", "page": page, "url": url, "status": 200, "cached": False, "bytes": len(wt)}
            else:
                err = data.get("error", {}).get("info", "Missing parse payload")
                return {"source": "Wikipedia API", "page": page, "url": url, "status": 404, "cached": False, "error": err}
        return {"source": "Wikipedia API", "page": page, "url": url, "status": r.status_code, "cached": False}
    except Exception as e:
        return {"source": "Wikipedia API", "page": page, "url": url, "status": "ERROR", "cached": False, "error": str(e)}


def fetch_web_url(name: str, url: str, delay: float = 2.0):
    out_html = WEB_DIR / f"{name}.html"
    if out_html.exists() and out_html.stat().st_size > 500:
        return {"source": name, "url": url, "status": 200, "cached": True, "bytes": out_html.stat().st_size}

    time.sleep(delay)
    try:
        r = requests.get(url, headers=BROWSER_HEADERS, timeout=15)
        if r.status_code == 200:
            out_html.write_text(r.text, encoding="utf-8", errors="ignore")
        return {"source": name, "url": url, "status": r.status_code, "cached": False, "bytes": len(r.text)}
    except Exception as e:
        return {"source": name, "url": url, "status": "ERROR", "cached": False, "error": str(e)}


def main():
    print("==========================================================")
    print("PHASE 1: LIVE INTERNET GROUND-TRUTH HARVESTING")
    print("==========================================================\n")
    logs = []

    print("[1/2] Fetching Wikipedia MediaWiki API wikitext for all 17 tournament pages...")
    for page in WIKI_PAGES:
        res = fetch_wiki_api(page)
        logs.append(res)
        print(f"  [{res['status']}] {page:38s} ({res.get('bytes', 0):,} bytes)")

    print("\n[2/2] Polling external football statistics endpoints...")
    for name, url in WEB_URLS:
        res = fetch_web_url(name, url)
        logs.append(res)
        print(f"  [{res['status']}] {name:16s} -> {url}")

    log_path = CACHE_DIR / "fetch_log.json"
    log_path.write_text(json.dumps(logs, indent=2), encoding="utf-8")
    print(f"\n[COMPLETE] Fetch log saved to {log_path}")


if __name__ == "__main__":
    main()
