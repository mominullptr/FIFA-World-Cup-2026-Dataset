"""
scripts/etl/audit_against_internet.py
Phase 2: Forensic Comparison of v2.0 Dataset against Live Internet Ground Truth
(Wikipedia MediaWiki API wikitext for all 104 matches + FIFA/FBref/Statz AI benchmarks).
"""

import json
import re
import sys
import unicodedata
from pathlib import Path
import pandas as pd

if sys.stdout:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

ROOT_DIR = Path(__file__).resolve().parents[2]
WIKI_DIR = ROOT_DIR / "data" / "internet_audit_cache" / "wikipedia"
DATA_CSV = ROOT_DIR / "data" / "csv"
OUT_JSON = ROOT_DIR / "data" / "internet_audit_cache" / "internet_audit_diff.json"

TEAM_ALIASES = {
    "MEX": 1, "RSA": 2, "KOR": 3, "CZE": 4,
    "CAN": 5, "BIH": 6, "QAT": 7, "SUI": 8,
    "BRA": 9, "MAR": 10, "HAI": 11, "SCO": 12,
    "USA": 13, "PAR": 14, "AUS": 15, "TUR": 16,
    "GER": 17, "CUW": 18, "CIV": 19, "ECU": 20,
    "NED": 21, "JPN": 22, "SWE": 23, "TUN": 24,
    "BEL": 25, "EGY": 26, "IRN": 27, "NZL": 28,
    "ESP": 29, "CPV": 30, "KSA": 31, "URU": 32,
    "FRA": 33, "SEN": 34, "IRQ": 35, "NOR": 36,
    "ARG": 37, "ALG": 38, "AUT": 39, "JOR": 40,
    "POR": 41, "COD": 42, "UZB": 43, "COL": 44,
    "ENG": 45, "CRO": 46, "GHA": 47, "PAN": 48,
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


def norm(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s)) if unicodedata.category(c) != "Mn").lower().strip()


def parse_wiki_matches():
    files = [f"2026_FIFA_World_Cup_Group_{chr(c)}.wikitext" for c in range(ord("A"), ord("M"))]
    files += ["2026_FIFA_World_Cup_round_of_32.wikitext", "2026_FIFA_World_Cup_knockout_stage.wikitext", "2026_FIFA_World_Cup_final.wikitext"]

    parsed_matches = []
    for fname in files:
        fpath = WIKI_DIR / fname
        if not fpath.exists():
            continue
        text = fpath.read_text(encoding="utf-8")

        # Split by ===Team A vs Team B=== or ===Final=== / ===Third place play-off===
        sections = re.split(r"\n===([^=\n]+)===\n", text)
        for i in range(1, len(sections), 2):
            title = sections[i].strip()
            body = sections[i + 1]
            if "Football box" not in body and "football box" not in body:
                continue

            # Extract team codes
            m1 = re.search(r"\|team1\s*=\s*\{\{[^}]*?\|([A-Z]{3})\}\}", body)
            m2 = re.search(r"\|team2\s*=\s*\{\{[^}]*?\|([A-Z]{3})\}\}", body)
            t1_id = TEAM_ALIASES.get(m1.group(1)) if m1 else None
            t2_id = TEAM_ALIASES.get(m2.group(1)) if m2 else None

            if not t1_id or not t2_id:
                # Fallback from section title
                if " vs " in title:
                    p1, p2 = [x.strip() for x in title.split(" vs ", 1)]
                    t1_id = t1_id or NAME_TO_ID.get(p1)
                    t2_id = t2_id or NAME_TO_ID.get(p2)

            # Extract score
            ms = re.search(r"\|score\s*=\s*(?:\{\{score link\|[^|]+\|)?([0-9]+)[–-]([0-9]+)", body)
            s1, s2 = (int(ms.group(1)), int(ms.group(2))) if ms else (None, None)

            # Extract AET & Penalties
            is_aet = bool(re.search(r"\|aet\s*=\s*yes", body, re.I))
            mp = re.search(r"\|penaltyscore\s*=\s*([0-9]+)[–-]([0-9]+)", body)
            p1, p2 = (int(mp.group(1)), int(mp.group(2))) if mp else (None, None)

            # Extract attendance
            ma = re.search(r"\|attendance\s*=\s*([0-9,]+)", body)
            att = int(ma.group(1).replace(",", "")) if ma else None

            # Extract player cards from lineup tables (exclude technical staff)
            # Split body into two team lineup tables
            table_splits = re.split(r'\|\{\|\s*style="font-size:90%|(?:\{\|\s*style="font-size:90%)', body)
            cards = []
            # Better: iterate line by line tracking which team table we are in
            in_team_idx = 0
            for line in body.splitlines():
                if 'style="font-size:90%' in line:
                    in_team_idx += 1
                    continue
                if "abbr|TS" in line or "Technical staff" in line or "'''—'''" in line:
                    continue
                if not ("{{yel" in line or "{{sent off" in line):
                    continue
                m_row = re.search(r"'''(\d+)'''\s*\|\|\s*\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", line)
                if not m_row:
                    continue
                pname = m_row.group(3) if m_row.group(3) else m_row.group(2)
                card_tid = t1_id if in_team_idx <= 1 else t2_id

                # Yellow card: {{yel|min}}
                for ym in re.findall(r"\{\{yel\|([^}]+)\}\}", line):
                    cards.append({"team_id": card_tid, "player": pname, "type": "Yellow Card", "minute": ym.strip()})

                # Sent off: {{sent off|0|min}} (straight red) or {{sent off|2|min1|min2}} (2nd yellow)
                for sm in re.findall(r"\{\{sent off\|([^}]+)\}\}", line):
                    parts = [x.strip() for x in sm.split("|")]
                    if parts[0] == "2" and len(parts) >= 3:
                        # 2 yellow cards -> 1st yellow, 2nd yellow (dismissal)
                        cards.append({"team_id": card_tid, "player": pname, "type": "Yellow Card", "minute": parts[1]})
                        cards.append({"team_id": card_tid, "player": pname, "type": "Second Yellow", "minute": parts[2]})
                    elif parts[0] == "2" and len(parts) == 2:
                        cards.append({"team_id": card_tid, "player": pname, "type": "Second Yellow", "minute": parts[1]})
                    else:
                        min_val = parts[1] if len(parts) > 1 else (parts[0] if parts else "90")
                        cards.append({"team_id": card_tid, "player": pname, "type": "Red Card", "minute": min_val})

            parsed_matches.append({
                "source_file": fname,
                "title": title,
                "team1_id": t1_id,
                "team2_id": t2_id,
                "score1": s1,
                "score2": s2,
                "is_aet": is_aet,
                "pen1": p1,
                "pen2": p2,
                "attendance": att,
                "cards": cards,
            })

    return parsed_matches


def main():
    print("==========================================================")
    print("PHASE 2: FORENSIC AUDIT AGAINST LIVE INTERNET RECORDS")
    print("==========================================================\n")

    matches_df = pd.read_csv(DATA_CSV / "matches.csv")
    teams_df = pd.read_csv(DATA_CSV / "teams.csv")
    events_df = pd.read_csv(DATA_CSV / "match_events.csv")
    pstats_df = pd.read_csv(DATA_CSV / "player_stats.csv")
    tstats_df = pd.read_csv(DATA_CSV / "match_team_stats.csv")
    tname_map = dict(zip(teams_df["team_id"], teams_df["team_name"]))

    wiki_matches = parse_wiki_matches()
    print(f"Parsed {len(wiki_matches)} match reports from live Wikipedia wikitext.\n")

    # Map wiki matches to dataset match_id
    # Note: Knockout stage page also includes Round of 32 transclusions or R16+QF+SF+3P+F
    # Match by (team1_id, team2_id, score1, score2)
    score_mismatches = []
    card_diffs = []
    matched_ids = set()

    for wm in wiki_matches:
        t1, t2 = wm["team1_id"], wm["team2_id"]
        if not t1 or not t2:
            continue
        sub = matches_df[((matches_df["home_team_id"] == t1) & (matches_df["away_team_id"] == t2)) |
                         ((matches_df["home_team_id"] == t2) & (matches_df["away_team_id"] == t1))]
        if len(sub) == 0:
            continue
        # If multiple (e.g. group + knockout rematch? check score)
        m_row = sub.iloc[0]
        if len(sub) > 1:
            for _, cand in sub.iterrows():
                if int(cand["home_score"]) == wm["score1"] and int(cand["away_score"]) == wm["score2"]:
                    m_row = cand
                    break

        mid = int(m_row["match_id"])
        if mid in matched_ids:
            continue
        matched_ids.add(mid)

        # Check scoreline
        ds_h, ds_a = int(m_row["home_score"]), int(m_row["away_score"])
        if wm["score1"] is not None and (ds_h != wm["score1"] or ds_a != wm["score2"]):
            score_mismatches.append((mid, wm["title"], f"{ds_h}-{ds_a}", f"{wm['score1']}-{wm['score2']}"))

        # Compare card counts
        w_yc = sum(1 for c in wm["cards"] if c["type"] == "Yellow Card")
        w_2y = sum(1 for c in wm["cards"] if c["type"] == "Second Yellow")
        w_rc = sum(1 for c in wm["cards"] if c["type"] == "Red Card")

        m_ev = events_df[events_df["match_id"] == mid]
        ds_yc = int((m_ev["event_type"] == "Yellow Card").sum())
        ds_rc = int((m_ev["event_type"] == "Red Card").sum())

        if ds_yc != (w_yc + w_2y) or ds_rc != (w_rc + w_2y):
            card_diffs.append({
                "match_id": mid,
                "title": wm["title"],
                "ds_yc": ds_yc,
                "wiki_yc_only": w_yc,
                "wiki_2y": w_2y,
                "ds_rc": ds_rc,
                "wiki_straight_rc": w_rc,
                "wiki_cards": wm["cards"],
            })

    print(f"[1] Matched {len(matched_ids)}/104 matches from live Wikipedia wikitext.")
    print(f"    Scoreline mismatches: {len(score_mismatches)}")
    for sm in score_mismatches:
        print(f"      [MISMATCH] Match {sm[0]} ({sm[1]}): dataset={sm[2]} vs wiki={sm[3]}")

    print(f"\n[2] Card Discrepancies across matched matches: {len(card_diffs)}")
    for cd in card_diffs[:40]:
        print(f"    M{cd['match_id']:3d} ({cd['title']:32s}): DS(YC={cd['ds_yc']}, RC={cd['ds_rc']}) vs Wiki(YC={cd['wiki_yc_only']}, 2Y={cd['wiki_2y']}, StraightRC={cd['wiki_straight_rc']})")
    if len(card_diffs) > 40:
        print(f"    ... and {len(card_diffs) - 40} more matches.")

    # [3] Check specific Prompt Benchmarks
    print("\n[3] Hard Benchmark Assertions:")
    print("  -- Top Scorers --")
    for name_q, exp in [("Mbappe", 10), ("Messi", 8), ("Bellingham", 7), ("Haaland", 7), ("Dembele", 6)]:
        hits = pstats_df[pstats_df["player_name"].apply(lambda x: name_q.lower() in norm(x))]
        for _, r in hits.iterrows():
            if r["goals"] > 0:
                print(f"    {r['player_name']:35s} (Team {r['team_id']:2d}): goals={r['goals']} (expected {exp}) -> {'OK' if r['goals']==exp else 'DIFF'}")

    print("  -- Top Assists --")
    for name_q, exp in [("Olise", 7), ("Messi", 4), ("Odegaard", 4), ("Mbappe", 4), ("Brahim Diaz", 4), ("Guimaraes", 4)]:
        hits = pstats_df[pstats_df["player_name"].apply(lambda x: name_q.lower() in norm(x))]
        for _, r in hits.iterrows():
            if r["assists"] > 0:
                print(f"    {r['player_name']:35s} (Team {r['team_id']:2d}): assists={r['assists']} (expected {exp}) -> {'OK' if r['assists']==exp else 'DIFF'}")

    print("  -- Clean Sheets (Unai Simon = 7) --")
    us = pstats_df[pstats_df["player_name"].apply(lambda x: "simon" in norm(x))]
    for _, r in us[us["team_id"] == 29].iterrows():
        print(f"    {r['player_name']:35s}: clean_sheets={r['clean_sheets']} (expected 7)")

    print("  -- Team Totals & Statz AI 264 YC Benchmark --")
    statz_bench = {
        "Argentina": 14, "Egypt": 12, "Canada": 11, "Paraguay": 9, "England": 8,
        "Brazil": 8, "Ecuador": 8, "USA": 7, "Switzerland": 7, "Colombia": 7,
        "Portugal": 7, "Morocco": 7, "Bosnia and Herzegovina": 7, "Haiti": 7, "Curaçao": 7
    }
    team_yc = tstats_df.groupby("team_id")["yellow_cards"].sum().to_dict()
    team_rc = tstats_df.groupby("team_id")["red_cards"].sum().to_dict()
    team_gf = tstats_df.groupby("team_id")["goals_for"].sum().to_dict()
    for tname, exp_yc in statz_bench.items():
        tid = NAME_TO_ID[tname]
        print(f"    {tname:24s}: DS_YC={team_yc.get(tid,0):2d}, DS_RC={team_rc.get(tid,0):2d} (Statz YC={exp_yc}) | GF={team_gf.get(tid,0)}")

    print(f"\n    Total DS Yellow Cards = {tstats_df['yellow_cards'].sum()} | Total DS Red Cards = {tstats_df['red_cards'].sum()}")

    OUT_JSON.write_text(json.dumps({
        "matched_count": len(matched_ids),
        "missing_match_ids": sorted(set(range(1, 105)) - matched_ids),
        "score_mismatches": score_mismatches,
        "card_diffs": card_diffs,
    }, indent=2), encoding="utf-8")
    print(f"\nSaved detailed audit diff to {OUT_JSON}")


if __name__ == "__main__":
    main()
