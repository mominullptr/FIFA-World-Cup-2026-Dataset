"""
scripts/etl/fetch_fifa_pmsr.py
Politely fetches and caches all 104 Official FIFA Post-Match Summary Reports (PMSR)
from fifatrainingcentre.com URLs cited in cached Wikipedia match reports.
"""
import glob
import json
import os
import re
import shutil
import time
import urllib.request
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]
CACHE_DIR = ROOT_DIR / "data" / "internet_audit_cache" / "fifa" / "pmsr"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; FIFA-WC2026-Dataset-Auditor/2.0; academic research)"}


def collect_urls():
    teams = pd.read_csv(ROOT_DIR / "data" / "csv" / "teams.csv").set_index("team_id")["fifa_code"].to_dict()
    matches = pd.read_csv(ROOT_DIR / "data" / "csv" / "matches.csv")

    urls_by_box = {}
    for wf in glob.glob(str(ROOT_DIR / "data" / "internet_audit_cache" / "wikipedia" / "*.wikitext")):
        txt = open(wf, encoding="utf-8").read()
        for m in re.finditer(r"\{\{#invoke:football box\|", txt, re.I):
            seg = txt[m.start():m.start() + 3500]
            t1 = re.search(r"\|\s*team1\s*=\s*\{\{#invoke:flag\|[^|]+\|([A-Z]{3})", seg)
            t2 = re.search(r"\|\s*team2\s*=\s*\{\{#invoke:flag\|[^|]+\|([A-Z]{3})", seg)
            pm = re.search(r"https?://[^\s|\]]+PMSR[^\s|\]]+\.pdf", seg, re.I)
            if t1 and t2 and pm:
                urls_by_box[(t1.group(1), t2.group(1))] = pm.group(0)
    fn_txt = open(ROOT_DIR / "data" / "internet_audit_cache" / "wikipedia" / "2026_FIFA_World_Cup_final.wikitext", encoding="utf-8").read()
    pm_f = re.search(r"https?://[^\s|\]]+PMSR[^\s|\]]+\.pdf", fn_txt, re.I)
    if pm_f:
        urls_by_box[("ESP", "ARG")] = pm_f.group(0)

    out = []
    for _, mr in matches.iterrows():
        mid = int(mr["match_id"])
        hc, ac = teams[int(mr["home_team_id"])], teams[int(mr["away_team_id"])]
        url = urls_by_box.get((hc, ac)) or urls_by_box.get((ac, hc))
        assert url, f"Missing PMSR URL for M{mid} {hc}-{ac}"
        out.append((mid, hc, ac, url))
    return out


def main():
    items = collect_urls()
    # Reuse M035 and M104 if already in scratch
    for mid_s, sname in [(35, "PMSR_M035.pdf"), (104, "PMSR_M104.pdf")]:
        sp = ROOT_DIR / "scratch" / sname
        # find target filename
        for mid, hc, ac, _ in items:
            if mid == mid_s:
                dst = CACHE_DIR / f"M{mid:03d}_{hc}_v_{ac}.pdf"
                if sp.exists() and not dst.exists():
                    shutil.copy2(sp, dst)

    fetched = cached = failed = 0
    errors = []
    url_map = {}
    for mid, hc, ac, url in items:
        dst = CACHE_DIR / f"M{mid:03d}_{hc}_v_{ac}.pdf"
        url_map[str(mid)] = {"match_id": mid, "home": hc, "away": ac, "url": url, "file": dst.name}
        if dst.exists() and dst.stat().st_size > 50000:
            cached += 1
            continue
        ok = False
        last_err = None
        for attempt in range(1, 4):
            try:
                time.sleep(0.4 * attempt)
                req = urllib.request.Request(url, headers=HEADERS)
                with urllib.request.urlopen(req, timeout=25) as r:
                    data = r.read()
                if len(data) > 50000 and data[:4] == b"%PDF":
                    dst.write_bytes(data)
                    fetched += 1
                    ok = True
                    break
                last_err = f"Invalid PDF size={len(data)}"
            except Exception as e:
                last_err = str(e)
        if not ok:
            failed += 1
            errors.append((mid, hc, ac, url, last_err))
        if (fetched + cached) % 20 == 0:
            print(f"Progress: {fetched + cached}/{len(items)} (fetched={fetched}, cached={cached}, failed={failed})", flush=True)

    (CACHE_DIR / "pmsr_map.json").write_text(json.dumps(url_map, indent=2), encoding="utf-8")
    print(f"Done! Fetched={fetched}, Cached={cached}, Failed={failed}")
    if errors:
        print("Errors:", errors[:10])


if __name__ == "__main__":
    main()
