"""
scripts/etl/reconcile_fifa_official.py
Complete Official FIFA & Wikipedia End-to-End Ground-Truth Reconciler.

Reconciles all core 3NF relational tables from cached official sources:
- data/internet_audit_cache/fifa/live/M*.json (104 official FIFA Match Center feeds)
- data/internet_audit_cache/fifa/timelines/M*.json (104 official FIFA Timeline feeds)
- data/internet_audit_cache/fifa/pdfs/M*.pdf (104 official FIFA FullTimeMatchReport PDFs)
- data/internet_audit_cache/fifa/pmsr/M*.pdf (104 official FIFA Post-Match Summary Reports - TSG xG & Saves)
- data/internet_audit_cache/fifa/player_id_map.json (1,248 verified FIFA <-> player_id mappings)
- data/internet_audit_cache/wikipedia/*.wikitext (Official MOTM, Referee clean names, Squad clean names)
"""

import csv
import glob
import json
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

import fitz
import pandas as pd

if sys.stdout:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

ROOT_DIR = Path(__file__).resolve().parents[2]
CACHE_DIR = ROOT_DIR / "data" / "internet_audit_cache"
FIFA_DIR = CACHE_DIR / "fifa"
WIKI_DIR = CACHE_DIR / "wikipedia"
DATA_CSV = ROOT_DIR / "data" / "csv"

VENUE_NAME_TO_ID = {
    "Mexico City Stadium": 1,
    "New York/New Jersey Stadium": 2,
    "Los Angeles Stadium": 3,
    "Dallas Stadium": 4,
    "BC Place Vancouver": 5,
    "Toronto Stadium": 6,
    "Guadalajara Stadium": 7,
    "Monterrey Stadium": 8,
    "Atlanta Stadium": 9,
    "Boston Stadium": 10,
    "Houston Stadium": 11,
    "Kansas City Stadium": 12,
    "Miami Stadium": 13,
    "Philadelphia Stadium": 14,
    "San Francisco Bay Area Stadium": 15,
    "Seattle Stadium": 16,
}

# Normalize country names so referee neutrality checks match teams.csv (e.g., 'USA')
REF_COUNTRY_NORM = {
    "United States": "USA",
    "USA": "USA",
    "South Korea": "South Korea",
    "Korea Republic": "South Korea",
    "Czech Republic": "Czechia",
    "Czechia": "Czechia",
    "Turkey": "Türkiye",
    "Türkiye": "Türkiye",
    "Iran": "IR Iran",
    "IR Iran": "IR Iran",
    "Ivory Coast": "Côte d'Ivoire",
    "Cape Verde": "Cabo Verde",
    "DR Congo": "Congo DR",
}

TEAM_MANAGER_FIXES = {
    10: "Mohamed Ouahbi",                 # Morocco (MAR)
    23: "Graham Potter",                  # Sweden (SWE)
    24: "Sabri Lamouchi / Hervé Renard",  # Tunisia (TUN): Lamouchi M12, Renard M36 & M59
    25: "Rudi Garcia",                    # Belgium (BEL)
}

CLUB_NAME_FIXES = {
    "Ba ş ak ş ehir FK": "Başakşehir FK",
    "FC Tatran Pre š ov": "FC Tatran Prešov",
    "FC Viktoria Plze ň": "FC Viktoria Plzeň",
    "I ğ dır FK": "Iğdır FK",
    "Jagiellonia Bia ł ystok": "Jagiellonia Białystok",
    "Kasımpa ş a SK": "Kasımpaşa SK",
    "Lechia Gda ń sk": "Lechia Gdańsk",
    "Widzew Ł ód ź": "Widzew Łódź",
    "Š K Slovan Bratislava": "ŠK Slovan Bratislava",
}


def norm(s):
    s = unicodedata.normalize("NFKD", str(s))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-zA-Z0-9\s]", " ", s).lower().strip()


def clean_wikitext(s):
    s = re.sub(r"<ref[^>]*/>", "", s)
    s = re.sub(r"<ref.*?</ref>", "", s, flags=re.S)
    s = re.sub(r"<ref[^>]*>.*", "", s, flags=re.S)
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"\{\{#invoke:[^}]+\}\}", "", s)
    s = re.sub(r"\[\[([^|\]]+\|)?([^\]]+)\]\]", r"\2", s)
    s = re.sub(r"\{\{[^}]+\}\}", "", s)
    s = re.sub(r"''+", "", s)
    return " ".join(s.split())


def normalize_event_min(min_str, period, full_dur):
    if not min_str:
        if period == 4:
            return 45
        if period == 6:
            return 90
        if period == 8:
            return 105
        return 0
    s = str(min_str)
    base = int(re.findall(r"\d+", s.split("+")[0])[0])
    if period == 3:
        return max(1, min(45, base))
    if period == 4:
        return 45
    if period == 5:
        return max(46, min(90, base))
    if period == 6:
        return 90
    if period == 7:
        return max(91, min(105, base))
    if period == 8:
        return 105
    if period == 9:
        return max(106, min(120, base))
    if period == 10:
        return full_dur
    if period == 11:
        return 121
    return max(1, min(full_dur, base))


def normalize_sub_min(min_str, period, full_dur):
    if period == 4 or not min_str:
        return 45
    if period == 6:
        return 90
    if period == 8:
        return 105
    s = str(min_str)
    has_plus = "+" in s
    base = int(re.findall(r"\d+", s.split("+")[0])[0])
    if period == 3:
        if has_plus or base >= 45:
            return 45
        return max(1, base)
    if period == 5:
        if base >= 90 or (has_plus and base >= 90):
            return 89 if full_dur == 90 else 90
        return max(46, base)
    if period == 7:
        return min(105, max(91, base))
    if period == 9:
        if base >= 120:
            return 119
        return max(106, base)
    return min(full_dur - 1, base)


def parse_fulltime_pdf(pdf_path):
    """Extracts Team Statistics (Page 3/4) and Player Summary (Page 4/5) from FullTimeMatchReport PDF."""
    doc = fitz.open(str(pdf_path))
    p3 = {}
    p4_players = {"home": [], "away": []}
    for pg in doc:
        txt = pg.get_text("text")
        if "Ball possession" in txt and "Attempts at Goal (Total/On Target)" in txt:
            lines = [l.strip() for l in txt.splitlines() if l.strip()]
            idx_st = lines.index("Statistics")
            c1 = re.search(r"\(([A-Z]{3})\)", lines[idx_st - 2]).group(1)
            c2 = re.search(r"\(([A-Z]{3})\)", lines[idx_st - 1]).group(1)

            def pair(lbl):
                i = lines.index(lbl, idx_st)
                return lines[i - 1], lines[i + 1]

            poss = pair("Ball possession")
            aog = pair("Attempts at Goal (Total/On Target)")
            fls = pair("Fouls Against")
            crn = pair("Corners")
            off = pair("Offsides")
            for idx_side, c in enumerate((c1, c2)):
                sh, sot = [int(x) for x in aog[idx_side].split("/")]
                p3[c] = {
                    "possession_pct": int(poss[idx_side].rstrip("%")),
                    "total_shots": sh,
                    "shots_on_target": sot,
                    "fouls": int(fls[idx_side]),
                    "corners": int(crn[idx_side]),
                    "offsides": int(off[idx_side]),
                }
        if "AoG/OT" in txt:
            lines = [l.strip() for l in txt.splitlines() if l.strip()]
            tot_idx = [i for i, l in enumerate(lines) if l == "TOTAL"]
            r_idx = [i for i, l in enumerate(lines) if i > 10 and l == "R" and lines[i - 1] == "2Y" and lines[i - 2] == "Y"]
            assert len(tot_idx) == 2 and len(r_idx) == 2, f"Bad P4 structure in {pdf_path}"
            for side_idx, (ri, ti) in enumerate(zip(r_idx, tot_idx)):
                side = "home" if side_idx == 0 else "away"
                sub = lines[ri + 1 : ti]
                i = 0
                while i < len(sub):
                    if sub[i] in ("SUBSTITUTES", "OWN GOALS"):
                        i += 1
                        continue
                    if sub[i].isdigit() and i + 1 < len(sub) and sub[i + 1] in ("GK", "DF", "MF", "FW"):
                        shirt = int(sub[i])
                        pos = sub[i + 1]
                        name = sub[i + 2]
                        j = i + 3
                        vals = []
                        while j < len(sub):
                            if sub[j] in ("SUBSTITUTES", "OWN GOALS"):
                                break
                            if sub[j].isdigit() and j + 1 < len(sub) and sub[j + 1] in ("GK", "DF", "MF", "FW"):
                                break
                            vals.append(sub[j])
                            j += 1
                        if len(vals) == 10:
                            vals = ["0"] + vals
                        assert len(vals) == 11, f"{pdf_path} {side} {shirt} {name} vals={vals}"
                        aog_s = [int(x.strip()) for x in vals[4].split("/")]
                        p4_players[side].append({
                            "shirt": shirt,
                            "pos": pos,
                            "min": int(vals[0]),
                            "gs": int(vals[1]),
                            "gc": int(vals[2]),
                            "as": int(vals[3]),
                            "shots": aog_s[0],
                            "sot": aog_s[1],
                        })
                        i = j
                    else:
                        i += 1
    doc.close()
    assert len(p3) == 2, f"Missing Page 3 stats in {pdf_path}"
    return p3, p4_players


def parse_pmsr_pdf(pdf_path):
    """Extracts official FIFA TSG xG and Goal Prevention Total Goal Interventions (Saves)."""
    doc = fitz.open(str(pdf_path))
    xg_vals = None
    gp_saves = []
    for pg in doc:
        txt = pg.get_text("text")
        lines = [l.strip() for l in txt.splitlines() if l.strip()]
        if xg_vals is None and "Match Summary - Key Statistics" in txt and "xG (Expected Goals)" in txt:
            idx = lines.index("xG (Expected Goals)")
            xg_vals = (float(lines[idx - 1]), float(lines[idx + 1]))
        if lines and lines[0] == "Goal Prevention":
            tname = lines[1]
            idx_nsa = [i for i, l in enumerate(lines) if l == "Attempt" and i > 0 and lines[i - 1] == "No Save"]
            assert idx_nsa, f"Missing Goal Prevention header in {pdf_path} {tname}"
            start = idx_nsa[-1] + 1
            nums = []
            for v in lines[start : start + 10]:
                if re.match(r"^\d+$", v):
                    nums.append(int(v))
                else:
                    break
            assert len(nums) >= 2, f"Bad GP numbers in {pdf_path} {tname}: {lines[start:start+10]}"
            gp_saves.append((tname, nums[1]))  # nums[1] = Total Goal Interventions (Saves)
    doc.close()
    assert xg_vals is not None and len(gp_saves) == 2, f"Incomplete PMSR data in {pdf_path}: xG={xg_vals}, GP={gp_saves}"
    return xg_vals, gp_saves


def extract_wiki_match_metadata():
    """Extracts MOTM and clean referee names/countries for all 104 matches from cached Wikipedia wikitexts."""
    motm_map = {}
    ref_map = {}
    for wf in sorted(glob.glob(str(WIKI_DIR / "*.wikitext"))):
        bn = os.path.basename(wf)
        if not any(k in bn for k in ("Group_", "round_of_32", "knockout_stage", "final")):
            continue
        txt = open(wf, encoding="utf-8").read()
        if "final.wikitext" in bn:
            m_motm = re.search(r"'''(?:Man|Player) of the Match:'''\s*(?:<br\s*/?>|\n|\s)*([^\n]+)", txt)
            raw_m = clean_wikitext(re.sub(r"<br\s*/?>", " ", m_motm.group(1)))
            motm_map[("ESP", "ARG")] = re.sub(r"\s*\([^)]+\)\s*$", "", raw_m).strip()
            rf_f = re.search(r"\|\s*referee\s*=\s*([^\n]+)", txt)
            links = re.findall(r"\[\[([^|\]]+\|)?([^\]]+)\]\]", re.sub(r"<ref.*?</ref>|<ref[^/]*/>", "", rf_f.group(1)))
            ref_map[("ESP", "ARG")] = (links[0][1], links[1][1] if len(links) > 1 else "")
            continue
        boxes = list(re.finditer(r"\{\{#invoke:football box\|", txt, re.I))
        for idx_b, m in enumerate(boxes):
            pos = m.start()
            end_pos = boxes[idx_b + 1].start() if idx_b + 1 < len(boxes) else len(txt)
            area = txt[pos:end_pos]
            t1_m = re.search(r"\|\s*team1\s*=\s*\{\{#invoke:flag\|[^|]+\|([A-Z]{3})", area[:2500])
            t2_m = re.search(r"\|\s*team2\s*=\s*\{\{#invoke:flag\|[^|]+\|([A-Z]{3})", area[:2500])
            if not (t1_m and t2_m):
                continue
            pair = (t1_m.group(1), t2_m.group(1))
            mm1 = re.search(r"'''(?:Man|Player) of the Match:'''\s*(?:<br\s*/?>|\n|\s)*([^\n]+)", area)
            raw_m = clean_wikitext(re.sub(r"<br\s*/?>", " ", mm1.group(1))) if mm1 else ""
            motm_map[pair] = re.sub(r"\s*\([^)]+\)\s*$", "", raw_m).strip()
            rf = re.search(r"\|\s*referee\s*=\s*([^\n]+)", area[:2500])
            if rf:
                rclean = re.sub(r"<ref.*?</ref>|<ref[^/]*/>", "", rf.group(1))
                links = re.findall(r"\[\[([^|\]]+\|)?([^\]]+)\]\]", rclean)
                ref_map[pair] = (links[0][1] if links else clean_wikitext(rclean), links[1][1] if len(links) > 1 else "")
    return motm_map, ref_map


def reconcile_all():
    print("============================================================")
    print("OFFICIAL FIFA GROUND-TRUTH MASTER RECONCILIATION (104/104)")
    print("============================================================\n")

    mm = json.load(open(FIFA_DIR / "match_id_map.json", encoding="utf-8"))
    pmap_list = json.load(open(FIFA_DIR / "player_id_map.json", encoding="utf-8"))
    pmsr_map = json.load(open(FIFA_DIR / "pmsr" / "pmsr_map.json", encoding="utf-8"))

    bij = {(r["team_id"], str(r["fifa_id_player"])): r["player_id"] for r in pmap_list}
    pid_to_clean = {r["player_id"]: r["wiki_player_name"] for r in pmap_list}
    pid_to_shirt = {r["player_id"]: r["shirt_number"] for r in pmap_list}
    shirt_to_pid = {(r["team_id"], r["shirt_number"]): r["player_id"] for r in pmap_list}

    teams_df = pd.read_csv(DATA_CSV / "teams.csv")
    venues_df = pd.read_csv(DATA_CSV / "venues.csv")
    stages_df = pd.read_csv(DATA_CSV / "tournament_stages.csv")
    squads_df = pd.read_csv(DATA_CSV / "squads_and_players.csv")
    matches_df = pd.read_csv(DATA_CSV / "matches.csv")
    lineups_orig = pd.read_csv(DATA_CSV / "match_lineups.csv")

    fifa_team_map = {t["fifa_code"]: int(t["team_id"]) for _, t in teams_df.iterrows()}
    team_name_map = teams_df.set_index("team_id")["team_name"].to_dict()
    team_code_map = teams_df.set_index("team_id")["fifa_code"].to_dict()
    venue_map = venues_df.set_index("venue_id").to_dict("index")
    stage_map = stages_df.set_index("stage_id")["stage_name"].to_dict()

    # ---------------------------------------------------------
    # 1. Reconcile teams.csv
    # ---------------------------------------------------------
    print("[1/8] Reconciling teams.csv (managers verified against FIFA/Wikipedia)...")
    for tid, new_mgr in TEAM_MANAGER_FIXES.items():
        teams_df.loc[teams_df["team_id"] == tid, "manager_name"] = new_mgr
    teams_df.to_csv(DATA_CSV / "teams.csv", index=False)
    print(f"  [OK] teams.csv: {len(teams_df)} rows updated.")

    # ---------------------------------------------------------
    # 2. Reconcile squads_and_players.csv
    # ---------------------------------------------------------
    print("[2/8] Reconciling squads_and_players.csv (canonical player names & club diacritics)...")
    squads_df["player_name"] = squads_df["player_id"].map(pid_to_clean)
    squads_df["club_team"] = squads_df["club_team"].replace(CLUB_NAME_FIXES)
    assert squads_df["player_name"].isna().sum() == 0
    squads_df.to_csv(DATA_CSV / "squads_and_players.csv", index=False)
    pos_map = squads_df.set_index("player_id")["position"].to_dict()
    print(f"  [OK] squads_and_players.csv: {len(squads_df)} rows normalized cleanly.")

    # ---------------------------------------------------------
    # 3. Extract Wiki MOTM & Referees + Parse all 104 PMSR & FullTime PDFs
    # ---------------------------------------------------------
    print("[3/8] Parsing 104 Official FIFA Live JSONs, Timelines, PDFs & PMSR TSG Reports...")
    wiki_motm, wiki_ref = extract_wiki_match_metadata()

    # First pass over live files to build 42 official referees with verified tournament card stats
    ref_stats = {}  # fifa_ref_name -> {clean_name, country, matches, cards}
    pmsr_cache_file = FIFA_DIR / "pmsr" / "pmsr_extracted.json"
    pmsr_cache = json.loads(pmsr_cache_file.read_text(encoding="utf-8")) if pmsr_cache_file.exists() else {}
    pmsr_cache_out = {}
    parsed_matches = {}

    for mid in range(1, 105):
        info = mm[str(mid)]
        lj = json.loads((FIFA_DIR / "live" / f"M{mid:03d}_{info['IdMatch']}.json").read_text(encoding="utf-8"))
        tl = json.loads((FIFA_DIR / "timelines" / f"M{mid:03d}_{info['IdMatch']}.json").read_text(encoding="utf-8"))
        p3, p4p = parse_fulltime_pdf(FIFA_DIR / "pdfs" / f"M{mid:03d}_{info['IdMatch']}.pdf")
        hc, ac = lj["HomeTeam"]["IdCountry"], lj["AwayTeam"]["IdCountry"]
        htid, atid = fifa_team_map[hc], fifa_team_map[ac]

        if str(mid) in pmsr_cache:
            c_pmsr = pmsr_cache[str(mid)]
            h_xg, a_xg = c_pmsr["home_xg"], c_pmsr["away_xg"]
            h_saves, a_saves = c_pmsr["home_saves"], c_pmsr["away_saves"]
        else:
            pmsr_file = FIFA_DIR / "pmsr" / pmsr_map[str(mid)]["file"]
            xg_vals, gp_saves = parse_pmsr_pdf(pmsr_file)

            # Match GP team names to Home/Away accurately
            h_fifa_name = (lj["HomeTeam"].get("TeamName") or [{}])[0].get("Description", "")
            a_fifa_name = (lj["AwayTeam"].get("TeamName") or [{}])[0].get("Description", "")
            if norm(gp_saves[0][0]) == norm(h_fifa_name):
                h_saves, a_saves = gp_saves[0][1], gp_saves[1][1]
            elif norm(gp_saves[1][0]) == norm(h_fifa_name):
                h_saves, a_saves = gp_saves[1][1], gp_saves[0][1]
            else:
                # PMSR pages follow Home then Away order
                h_saves, a_saves = gp_saves[0][1], gp_saves[1][1]

            # Check xG order (PMSR Key Statistics Match header matches Home - Away)
            h_xg, a_xg = xg_vals
        pmsr_cache_out[str(mid)] = {
            "home_xg": h_xg, "away_xg": a_xg,
            "home_saves": h_saves, "away_saves": a_saves,
        }

        # Referee tracking
        off_ref = [o for o in lj.get("Officials", []) if o.get("OfficialType") == 1][0]
        fifa_ref_name = (off_ref.get("Name") or [{}])[0].get("Description", "")
        wref_pair = wiki_ref.get((hc, ac)) or wiki_ref.get((ac, hc))
        clean_ref_name = wref_pair[0] if (wref_pair and wref_pair[0]) else fifa_ref_name
        clean_ref_cntry = REF_COUNTRY_NORM.get(wref_pair[1], wref_pair[1]) if (wref_pair and wref_pair[1]) else off_ref.get("IdCountry", "")
        player_cards_m = sum(1 for s in ("HomeTeam", "AwayTeam") for b in lj[s].get("Bookings", []) if b.get("IdPlayer"))
        rs = ref_stats.setdefault(fifa_ref_name, {
            "fifa_name": fifa_ref_name,
            "name": clean_ref_name,
            "country": clean_ref_cntry,
            "matches": 0,
            "cards": 0,
        })
        rs["matches"] += 1
        rs["cards"] += player_cards_m

        parsed_matches[mid] = {
            "lj": lj, "tl": tl, "p3": p3, "p4p": p4p,
            "h_xg": h_xg, "a_xg": a_xg, "h_saves": h_saves, "a_saves": a_saves,
            "fifa_ref_name": fifa_ref_name,
        }

    (FIFA_DIR / "pmsr" / "pmsr_extracted.json").write_text(json.dumps(pmsr_cache_out, indent=2), encoding="utf-8")

    # Sort 42 referees deterministically by surname/name
    ref_list = sorted(ref_stats.values(), key=lambda x: norm(x["name"].split()[-1]) + "_" + norm(x["name"]))
    ref_rows = []
    fifa_ref_to_id = {}
    for idx_r, r in enumerate(ref_list, start=1):
        fifa_ref_to_id[r["fifa_name"]] = idx_r
        ref_rows.append({
            "referee_id": idx_r,
            "name": r["name"],
            "country": r["country"],
            "avg_cards_per_game": round(r["cards"] / r["matches"], 2),
        })
    refs_df = pd.DataFrame(ref_rows)
    refs_df.to_csv(DATA_CSV / "referees.csv", index=False)
    ref_name_map = refs_df.set_index("referee_id")["name"].to_dict()
    print(f"  [OK] referees.csv: {len(refs_df)} official FIFA World Cup 2026 referees built.")

    # ---------------------------------------------------------
    # 4. Build match_lineups.csv (5,408 rows), matches.csv, & match_events.csv
    # ---------------------------------------------------------
    print("[4/8] Rebuilding match_lineups.csv, match_events.csv, and matches.csv from FIFA Official telemetry...")

    new_lineups = []
    new_events = []
    new_matches = []
    new_detailed = []
    pen_goals_by_player = Counter()
    p4_agg_shots = Counter()
    p4_agg_sot = Counter()
    p4_agg_gc = Counter()
    match_gk_gc = {}  # (mid, pid) -> gc

    # Sort original lineups to preserve (match_id, lineup order per match/player)
    orig_lu_grouped = lineups_orig.sort_values(["match_id", "lineup_id"]).groupby("match_id")
    lineup_id_counter = 1

    # Also store per-match player minutes to assert every non-shootout event player played > 0
    played_mins_map = {}

    for mid in range(1, 105):
        pm = parsed_matches[mid]
        lj = pm["lj"]
        tl = pm["tl"]
        p4p = pm["p4p"]
        hc, ac = lj["HomeTeam"]["IdCountry"], lj["AwayTeam"]["IdCountry"]
        htid, atid = fifa_team_map[hc], fifa_team_map[ac]

        dt_str = lj["Date"]  # e.g. 2026-06-11T19:00:00Z
        m_date, m_ko = dt_str[:10], dt_str[11:16]
        stad_name = (lj.get("Stadium", {}).get("Name") or [{}])[0].get("Description", "")
        vid = VENUE_NAME_TO_ID[stad_name]
        rid = fifa_ref_to_id[pm["fifa_ref_name"]]
        orig_m = matches_df.loc[matches_df["match_id"] == mid].iloc[0]
        stage_id = int(orig_m["stage_id"])

        rt = {1: "Regular", 2: "Penalties", 3: "AET"}[lj.get("ResultType")]
        full_dur = 120 if rt in ("AET", "Penalties") else 90
        h_score = int(lj["HomeTeam"]["Score"])
        a_score = int(lj["AwayTeam"]["Score"])
        h_pen = int(lj["HomeTeamPenaltyScore"]) if rt == "Penalties" and lj.get("HomeTeamPenaltyScore") is not None else pd.NA
        a_pen = int(lj["AwayTeamPenaltyScore"]) if rt == "Penalties" and lj.get("AwayTeamPenaltyScore") is not None else pd.NA

        # Compute lineups minutes from Starting XI + Substitutions + Red Card dismissal cap
        match_mins = {}
        match_starters = {}
        starting_gks = {}
        for side, tid in (("HomeTeam", htid), ("AwayTeam", atid)):
            starters = {bij[(tid, str(p["IdPlayer"]))] for p in lj[side]["Players"] if p.get("Status") == 1}
            assert len(starters) == 11
            gk_starts = [pid for pid in starters if pos_map[pid] == "GK"]
            assert len(gk_starts) == 1, f"M{mid} {side} GK starters={gk_starts}"
            starting_gks[tid] = pid_to_clean[gk_starts[0]]

            enter_m = {pid: 0 for pid in starters}
            exit_m = {pid: full_dur for pid in starters}
            for sb in lj[side].get("Substitutions", []):
                pon = bij[(tid, str(sb["IdPlayerOn"]))]
                poff = bij[(tid, str(sb["IdPlayerOff"]))]
                m_sub = normalize_sub_min(sb.get("Minute"), sb.get("Period"), full_dur)
                exit_m[poff] = m_sub
                enter_m[pon] = m_sub
                exit_m[pon] = full_dur
            for b in lj[side].get("Bookings", []):
                if b.get("IdPlayer") and b["Card"] in (2, 3):
                    pid_b = bij[(tid, str(b["IdPlayer"]))]
                    rc_m = normalize_event_min(b.get("Minute"), b.get("Period"), full_dur)
                    exit_m[pid_b] = min(exit_m[pid_b], rc_m)

            for pid in [bij[(tid, str(p["IdPlayer"]))] for p in lj[side]["Players"]]:
                match_starters[pid] = 1 if pid in starters else 0
                if pid in enter_m:
                    mins = max(1, exit_m[pid] - enter_m[pid])
                else:
                    mins = 0
                match_mins[pid] = mins
                played_mins_map[(mid, pid)] = mins

        # Emit lineups preserving original (match_id, player_id) ordering
        for _, lr in orig_lu_grouped.get_group(mid).iterrows():
            pid = int(lr["player_id"])
            tid = int(lr["team_id"])
            mins = match_mins.get(pid, 0)
            played_mins_map.setdefault((mid, pid), mins)
            new_lineups.append({
                "lineup_id": lineup_id_counter,
                "match_id": mid,
                "player_id": pid,
                "team_id": tid,
                "is_starting_xi": match_starters.get(pid, 0),
                "tactical_position": pos_map[pid],
                "minutes_played": mins,
            })
            lineup_id_counter += 1

        # Aggregate Page 4 Shots, SOT, and GK GC!
        for side_s, tid in (("home", htid), ("away", atid)):
            team_gc_total = 0
            gk_pids_side = []
            for pr in p4p[side_s]:
                pid = shirt_to_pid[(tid, pr["shirt"])]
                p4_agg_shots[pid] += pr["shots"]
                p4_agg_sot[pid] += pr["sot"]
                if pos_map[pid] == "GK":
                    gk_pids_side.append(pid)
                    p4_agg_gc[pid] += pr["gc"]
                    match_gk_gc[(mid, pid)] = pr["gc"]
                    team_gc_total += pr["gc"]
            opp_score = a_score if side_s == "home" else h_score
            # M18 Iraq (1-4 Norway): FIFA FullTime PDF P4 omitted Aymen Hussein's 90+6' OG from sole GK Jalal Hassan's GC (3 vs 4 while playing all 103m)
            if mid == 18 and side_s == "home" and team_gc_total == 3 and opp_score == 4 and len(gk_pids_side) == 1:
                solo_gk = gk_pids_side[0]
                p4_agg_gc[solo_gk] += 1
                match_gk_gc[(mid, solo_gk)] += 1
                team_gc_total += 1
            assert team_gc_total == opp_score, f"M{mid} {side_s} GK GC sum {team_gc_total} != opp_score {opp_score}"

        # Resolve MOTM from Wikipedia
        wnm = wiki_motm.get((hc, ac)) or wiki_motm.get((ac, hc))
        assert wnm, f"Missing MOTM for M{mid}"
        cands = [r["player_id"] for r in pmap_list if r["team_id"] in (htid, atid)]
        potm_id, best_sc = None, -1.0
        for pid in cands:
            cn = pid_to_clean[pid]
            if norm(cn) == norm(wnm):
                potm_id, best_sc = pid, 2.0
                break
            sc = SequenceMatcher(None, norm(wnm), norm(cn)).ratio()
            if sc > best_sc:
                potm_id, best_sc = pid, sc
        assert best_sc >= 0.85 and played_mins_map[(mid, potm_id)] > 0, f"M{mid} MOTM bad: {wnm} -> {potm_id} sc={best_sc}"

        new_matches.append({
            "match_id": mid,
            "date": m_date,
            "kickoff_time_utc": m_ko,
            "stage_id": stage_id,
            "venue_id": vid,
            "home_team_id": htid,
            "away_team_id": atid,
            "home_score": h_score,
            "away_score": a_score,
            "home_penalty_score": h_pen,
            "away_penalty_score": a_pen,
            "status": "Completed",
            "result_type": rt,
            "home_xg": round(pm["h_xg"], 2),
            "away_xg": round(pm["a_xg"], 2),
            "referee_id": rid,
            "player_of_the_match_id": potm_id,
        })

        ven = venue_map[vid]
        new_detailed.append({
            "match_id": mid,
            "date": m_date,
            "kickoff_time_utc": m_ko,
            "stage_name": stage_map[stage_id],
            "stadium_name": ven["stadium_name"],
            "city": ven["city"],
            "country": ven["country"],
            "home_team_name": team_name_map[htid],
            "home_fifa_code": hc,
            "away_team_name": team_name_map[atid],
            "away_fifa_code": ac,
            "home_score": h_score,
            "away_score": a_score,
            "home_penalty_score": h_pen,
            "away_penalty_score": a_pen,
            "status": "Completed",
            "result_type": rt,
            "home_xg": round(pm["h_xg"], 2),
            "away_xg": round(pm["a_xg"], 2),
            "home_goalkeeper": starting_gks[htid],
            "away_goalkeeper": starting_gks[atid],
            "player_of_the_match_name": pid_to_clean[potm_id],
            "referee_name": ref_name_map[rid],
        })

        # Build match_events for this match!
        m_goals = []
        m_events = []
        for side, opp_tid in (("HomeTeam", atid), ("AwayTeam", htid)):
            tid = fifa_team_map[lj[side]["IdCountry"]]
            for g in lj[side].get("Goals", []):
                if g.get("Period") == 11:
                    continue
                min_n = 9 if (mid == 94 and g.get("Minute") == "0'") else normalize_event_min(g.get("Minute"), g.get("Period"), full_dur)
                if g.get("Type") == 3:
                    # Own goal: attribute to offending player's OWN team (opp_tid)
                    g_pid = bij[(opp_tid, str(g["IdPlayer"]))]
                    assert played_mins_map[(mid, g_pid)] > 0
                    m_events.append((min_n, 1, opp_tid, g_pid, "Own Goal"))
                else:
                    g_pid = bij[(tid, str(g["IdPlayer"]))]
                    assert played_mins_map[(mid, g_pid)] > 0
                    if g.get("Type") == 1:
                        pen_goals_by_player[g_pid] += 1
                    m_goals.append((tid, min_n, g_pid))
                    m_events.append((min_n, 0, tid, g_pid, "Goal"))

            for b in lj[side].get("Bookings", []):
                if not b.get("IdPlayer"):
                    continue
                b_pid = bij[(tid, str(b["IdPlayer"]))]
                assert (mid, b_pid) in played_mins_map, f"M{mid} booked player {b_pid} not in lineup"
                b_min = normalize_event_min(b.get("Minute"), b.get("Period"), full_dur)
                ctype = {1: "Yellow Card", 2: "Red Card", 3: "Second Yellow Card"}[b["Card"]]
                prio = 3 if b["Card"] == 1 else (4 if b["Card"] == 3 else 5)
                m_events.append((b_min, prio, tid, b_pid, ctype))

        # Assists from FIFA Timelines Type 1 + PDF P2 M023 & M055
        idteam_map = {lj["HomeTeam"]["IdTeam"]: htid, lj["AwayTeam"]["IdTeam"]: atid}
        raw_assists = []
        for e in tl["Event"]:
            if e["Type"] == 1:
                atid_e = idteam_map[e["IdTeam"]]
                apid_e = bij[(atid_e, str(e["IdPlayer"]))]
                amin_e = 9 if (mid == 94 and e.get("MatchMinute") == "0'") else normalize_event_min(e.get("MatchMinute"), e.get("Period"), full_dur)
                raw_assists.append((atid_e, amin_e, apid_e))
        if mid == 23:
            raw_assists.append((fifa_team_map["GHA"], 90, next(r["player_id"] for r in pmap_list if r["fifa_code"] == "GHA" and "Thomas-Asante" in r["wiki_player_name"])))
        if mid == 55:
            raw_assists.append((fifa_team_map["TUR"], 90, next(r["player_id"] for r in pmap_list if r["fifa_code"] == "TUR" and "Uzun" in r["wiki_player_name"])))

        # Pair each assist cleanly to its corresponding Goal (allow +-1 min boundary, align to exact Goal minute!)
        used_g = set()
        for atid_e, amin_e, apid_e in raw_assists:
            assert played_mins_map[(mid, apid_e)] > 0, f"M{mid} assist player {apid_e} played 0 mins"
            cands_g = [(abs(gmn - amin_e), gi, gmn) for gi, (gtid, gmn, gpid) in enumerate(m_goals) if gi not in used_g and gtid == atid_e and gpid != apid_e and abs(gmn - amin_e) <= 1]
            assert cands_g, f"M{mid} unmatched assist {atid_e} {amin_e} {apid_e}"
            _, best_gi, matched_gmn = min(cands_g)
            used_g.add(best_gi)
            m_events.append((matched_gmn, 2, atid_e, apid_e, "Assist"))

        # VAR Reviews from Official FIFA Timelines Type 71 (NULL team_id/player_id where FIFA has None)
        for e in tl["Event"]:
            if e["Type"] == 71:
                vmin = normalize_event_min(e.get("MatchMinute"), e.get("Period"), full_dur)
                m_events.append((vmin, 6, None, None, "VAR Review"))

        # Penalty Shootout kicks in chronological order
        so_seq = 0
        for e in tl["Event"]:
            if e.get("Period") == 11 and e["Type"] in (41, 60):
                so_tid = idteam_map[e["IdTeam"]]
                so_pid = bij[(so_tid, str(e["IdPlayer"]))]
                so_type = "Penalty Shootout Goal" if e["Type"] == 41 else "Penalty Shootout Miss"
                m_events.append((121, 10 + so_seq, so_tid, so_pid, so_type))
                so_seq += 1

        m_events.sort(key=lambda x: (x[0], x[1]))
        for mn, _, etid, epid, etype in m_events:
            new_events.append({
                "event_id": len(new_events) + 1,
                "match_id": mid,
                "minute": mn,
                "event_type": etype,
                "team_id": etid if etid is not None else pd.NA,
                "player_id": epid if epid is not None else pd.NA,
            })

    # Write match_lineups, matches, matches_detailed, match_events
    lu_out = pd.DataFrame(new_lineups)
    lu_out.to_csv(DATA_CSV / "match_lineups.csv", index=False)

    m_out = pd.DataFrame(new_matches)
    for c in ("home_penalty_score", "away_penalty_score"):
        m_out[c] = pd.Series(m_out[c], dtype="Int64")
    m_out.to_csv(DATA_CSV / "matches.csv", index=False)

    det_out = pd.DataFrame(new_detailed)
    for c in ("home_penalty_score", "away_penalty_score"):
        det_out[c] = pd.Series(det_out[c], dtype="Int64")
    det_out.to_csv(DATA_CSV / "matches_detailed.csv", index=False)

    ev_out = pd.DataFrame(new_events)
    for c in ("team_id", "player_id"):
        ev_out[c] = pd.Series(ev_out[c], dtype="Int64")
    ev_out.to_csv(DATA_CSV / "match_events.csv", index=False)

    print(f"  [OK] match_lineups.csv: {len(lu_out)} rows | total minutes={int(lu_out['minutes_played'].sum()):,}")
    print(f"  [OK] match_events.csv: {len(ev_out)} rows | counts={ev_out['event_type'].value_counts().to_dict()}")
    print(f"  [OK] matches.csv & matches_detailed.csv: 104 rows synced.")

    # ---------------------------------------------------------
    # 5. Reconcile match_team_stats.csv (208 rows)
    # ---------------------------------------------------------
    print("[5/8] Reconciling match_team_stats.csv (Official FIFA PDF P3 + PMSR Saves + 5-Way Parity cols)...")
    ev_valid = ev_out[ev_out["team_id"].notna()].copy()
    ev_valid["team_id"] = ev_valid["team_id"].astype(int)
    ev_piv = ev_valid.groupby(["match_id", "team_id", "event_type"]).size().unstack(fill_value=0)
    for col in ("Goal", "Own Goal", "Assist", "Yellow Card", "Second Yellow Card", "Red Card"):
        if col not in ev_piv.columns:
            ev_piv[col] = 0
    mins_team = lu_out.groupby(["match_id", "team_id"])["minutes_played"].sum().to_dict()

    mts_rows = []
    team_gk_saves_map = {}  # (mid, pid) -> saves for multi-GK attribution!
    for _, mr in m_out.iterrows():
        mid = int(mr["match_id"])
        pm = parsed_matches[mid]
        lj, tl, p3 = pm["lj"], pm["tl"], pm["p3"]
        htid, atid = int(mr["home_team_id"]), int(mr["away_team_id"])
        hc, ac = team_code_map[htid], team_code_map[atid]
        idteam_map = {lj["HomeTeam"]["IdTeam"]: htid, lj["AwayTeam"]["IdTeam"]: atid}

        # Apportion team PMSR saves across GKs that played in the match (usually 1 GK -> 100%)
        tl_gp_by_pid = Counter()
        for e in tl["Event"]:
            if e["Type"] == 57 and e.get("IdPlayer") and e.get("IdTeam") in idteam_map:
                t_e = idteam_map[e["IdTeam"]]
                tl_gp_by_pid[bij[(t_e, str(e["IdPlayer"]))]] += 1

        potm_name = pid_to_clean[int(mr["player_of_the_match_id"])]
        for side_lbl, tid, code, opp_s, saves_val in (
            ("home", htid, hc, int(mr["away_score"]), pm["h_saves"]),
            ("away", atid, ac, int(mr["home_score"]), pm["a_saves"]),
        ):
            own_s = int(mr["home_score"]) if side_lbl == "home" else int(mr["away_score"])
            def get_ev(etype):
                return int(ev_piv.loc[(mid, tid), etype]) if (mid, tid) in ev_piv.index else 0
            n_2y = get_ev("Second Yellow Card")
            n_rc = get_ev("Red Card") + n_2y

            # GK saves distribution in this match
            played_gks = lu_out[(lu_out["match_id"] == mid) & (lu_out["team_id"] == tid) & (lu_out["tactical_position"] == "GK") & (lu_out["minutes_played"] > 0)]
            if len(played_gks) == 1:
                team_gk_saves_map[(mid, int(played_gks.iloc[0]["player_id"]))] = saves_val
            else:
                gk_pids = [int(r["player_id"]) for _, r in played_gks.iterrows()]
                tot_gp_tl = sum(tl_gp_by_pid[p] for p in gk_pids)
                if tot_gp_tl > 0:
                    # Apportion proportionally to Type 57 Goal Prevention count
                    rem = saves_val
                    sorted_gks = sorted(gk_pids, key=lambda p: tl_gp_by_pid[p], reverse=True)
                    alloc = {}
                    for gi, gp in enumerate(sorted_gks):
                        if gi == len(sorted_gks) - 1:
                            alloc[gp] = max(0, rem)
                        else:
                            v = round(saves_val * tl_gp_by_pid[gp] / tot_gp_tl)
                            alloc[gp] = min(rem, v)
                            rem -= alloc[gp]
                    for gp, av in alloc.items():
                        team_gk_saves_map[(mid, gp)] = av
                else:
                    # Assign by minutes_played ratio if Type 57 was 0 (e.g. both GKs 0 or late sub)
                    starter_gk = played_gks[played_gks["is_starting_xi"] == 1].iloc[0]["player_id"]
                    for gp in gk_pids:
                        team_gk_saves_map[(mid, gp)] = saves_val if gp == int(starter_gk) else 0

            st = p3[code]
            mts_rows.append({
                "match_id": mid,
                "team_id": tid,
                "goals": get_ev("Goal"),
                "own_goals": get_ev("Own Goal"),
                "goals_for": own_s,
                "goals_against": opp_s,
                "assists": get_ev("Assist"),
                "yellow_cards": get_ev("Yellow Card"),
                "second_yellow_cards": n_2y,
                "red_cards": n_rc,
                "minutes_played": int(mins_team[(mid, tid)]),
                "possession_pct": st["possession_pct"],
                "total_shots": st["total_shots"],
                "shots_on_target": st["shots_on_target"],
                "corners": st["corners"],
                "fouls": st["fouls"],
                "offsides": st["offsides"],
                "saves": saves_val,
                "player_of_the_match": potm_name,
                "data_source": "fifa.com",
                "last_updated": "2026-07-19",
            })

    mts_out = pd.DataFrame(mts_rows).sort_values(["match_id", "team_id"]).reset_index(drop=True)
    mts_out.to_csv(DATA_CSV / "match_team_stats.csv", index=False)
    print(f"  [OK] match_team_stats.csv: {len(mts_out)} rows | saves sum={int(mts_out['saves'].sum())}")

    # ---------------------------------------------------------
    # 6. Reconcile player_stats.csv (1,248 rows)
    # ---------------------------------------------------------
    print("[6/8] Reconciling player_stats.csv (1,248 rows with FIFA AoG/OT, GC, Clean Sheets, Saves)...")
    ev_p_valid = ev_out[ev_out["player_id"].notna()].copy()
    ev_p_valid["player_id"] = ev_p_valid["player_id"].astype(int)
    ev_p_piv = ev_p_valid.groupby(["player_id", "event_type"]).size().unstack(fill_value=0)
    for col in ("Goal", "Own Goal", "Assist", "Yellow Card", "Second Yellow Card", "Red Card"):
        if col not in ev_p_piv.columns:
            ev_p_piv[col] = 0

    mts_ga = mts_out.set_index(["match_id", "team_id"])["goals_against"].to_dict()
    lu_by_pid = lu_out.groupby("player_id")
    ps_rows = []
    for _, pr in squads_df.sort_values("player_id").iterrows():
        pid = int(pr["player_id"])
        tid = int(pr["team_id"])
        pos = pr["position"]
        plu = lu_by_pid.get_group(pid)
        mp = int((plu["minutes_played"] > 0).sum())
        ms = int(((plu["is_starting_xi"] == 1) & (plu["minutes_played"] > 0)).sum())
        mins_p = int(plu["minutes_played"].sum())

        def pev(et):
            return int(ev_p_piv.loc[pid, et]) if pid in ev_p_piv.index else 0

        g = pev("Goal")
        a = pev("Assist")
        yc = pev("Yellow Card")
        y2 = pev("Second Yellow Card")
        rc = pev("Red Card") + y2
        og = pev("Own Goal")
        pk = int(pen_goals_by_player.get(pid, 0))
        sh = int(p4_agg_shots.get(pid, 0))
        sot = int(p4_agg_sot.get(pid, 0))

        if pos == "GK":
            gc = int(p4_agg_gc.get(pid, 0))
            sav = sum(team_gk_saves_map.get((int(r["match_id"]), pid), 0) for _, r in plu.iterrows() if r["minutes_played"] > 0)
            cs = sum(
                1 for _, r in plu.iterrows()
                if r["minutes_played"] > 0 and r["is_starting_xi"] == 1 and mts_ga[(int(r["match_id"]), tid)] == 0 and match_gk_gc.get((int(r["match_id"]), pid), 0) == 0
            )
        else:
            gc = pd.NA
            sav = pd.NA
            cs = pd.NA

        ps_rows.append({
            "player_id": pid,
            "player_name": pr["player_name"],
            "team_id": tid,
            "position": pos,
            "matches_played": mp,
            "matches_started": ms,
            "minutes_played": mins_p,
            "goals": g,
            "assists": a,
            "shots": sh,
            "shots_on_target": sot,
            "yellow_cards": yc,
            "second_yellow_cards": y2,
            "red_cards": rc,
            "penalty_goals": pk,
            "own_goals": og,
            "clean_sheets": cs,
            "saves": sav,
            "goals_conceded": gc,
            "average_rating": pd.NA,
            "data_source": "fifa.com" if mp > 0 else "",
            "last_verified": "2026-07-19",
        })

    ps_out = pd.DataFrame(ps_rows)
    for col in ("clean_sheets", "saves", "goals_conceded"):
        ps_out[col] = pd.Series(ps_out[col], dtype="Int64")
    ps_out.to_csv(DATA_CSV / "player_stats.csv", index=False)

    # Assert exact GK saves parity between player_stats and match_team_stats!
    assert int(ps_out["saves"].dropna().sum()) == int(mts_out["saves"].sum()), "GK saves sum != team saves sum!"
    assert int(ps_out["goals_conceded"].dropna().sum()) == int(mts_out["goals_against"].sum()), "GK goals conceded sum != team goals_against sum!"
    print(f"  [OK] player_stats.csv: {len(ps_out)} rows | Goals={ps_out['goals'].sum()}, Assists={ps_out['assists'].sum()}, Shots={ps_out['shots'].sum()}, SOT={ps_out['shots_on_target'].sum()}, GK_Saves={int(ps_out['saves'].dropna().sum())}, GK_GC={int(ps_out['goals_conceded'].dropna().sum())}")
    print("\n[COMPLETE] Core CSV ground-truth reconciliation finished cleanly!")


if __name__ == "__main__":
    reconcile_all()
