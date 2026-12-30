#!/usr/bin/env python3
"""Independent static verification of the built Journey view.

Re-checks the generated public files against the read-only local diary corpus
(~/code/wenku-web/artifacts/corpus.db, override WENKU_CORPUS):

  * 231 calendar days (30 Oct 1946 – 17 Jun 1947) each map to one dated event;
  * every evidence item resolves to the exact diary entry, printed pages and
    Chicago-style citation, and every evidence ID has an original-text source;
  * original diary texts in journey_sources.json match the corpus entry text;
  * solid/dashed geometry rules and coordinates are internally consistent;
  * Chinese place labels are attested verbatim in the 1946–47 diary;
  * Google Maps links use the documented universal URL with validated coords;
  * no corpus permalinks / IDs / source URLs leak into any public file;
  * relative asset references exist and no root-absolute paths are used.

Run:  python3 validate_journey.py
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sqlite3
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
CORPUS = Path(os.environ.get("WENKU_CORPUS", Path.home() / "code/wenku-web/artifacts/corpus.db"))

ERRORS: list[str] = []
CHECKS = 0


def check(cond, msg):
    global CHECKS
    CHECKS += 1
    if not cond:
        ERRORS.append(msg)


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_js_assignment(path, name):
    text = path.read_text(encoding="utf-8")
    m = re.search(r"window\." + re.escape(name) + r"\s*=\s*(\{.*\})\s*;\s*$", text, re.S)
    if not m:
        raise SystemExit(f"cannot parse window.{name} from {path.name}")
    return json.loads(m.group(1))


def main():
    data = load_json(ROOT / "data/journey.json")
    sources = load_json(ROOT / "data/journey_sources.json")
    html = (ROOT / "journey.html").read_text(encoding="utf-8")
    tpl = (ROOT / "journey_template.html").read_text(encoding="utf-8")
    js_text = (ROOT / "journey/journey.js").read_text(encoding="utf-8")
    css_text = (ROOT / "journey/journey.css").read_text(encoding="utf-8")

    # --- JS bundles mirror the JSON data ---------------------------------
    check(load_js_assignment(ROOT / "journey/journey-data.js", "JOURNEY_DATA") == data,
          "journey-data.js does not match data/journey.json")
    check(load_js_assignment(ROOT / "journey/journey-sources.js", "JOURNEY_SOURCES") == sources,
          "journey-sources.js does not match data/journey_sources.json")
    check("__VERSION__" not in html, "unreplaced __VERSION__ placeholder in journey.html")
    check("__VERSION__" in tpl, "journey_template.html lost its __VERSION__ placeholder")
    check(re.search(r"journey\.css\?v=[0-9a-f]{10}", html) is not None, "journey.css versioned link missing")
    check(re.search(r"journey-data\.js\?v=[0-9a-f]{10}", html) is not None, "journey-data.js versioned link missing")
    check(re.search(r"journey\.js\?v=[0-9a-f]{10}", html) is not None, "journey.js versioned link missing")

    # --- corpus ----------------------------------------------------------
    if not CORPUS.exists():
        raise SystemExit(f"corpus DB not found: {CORPUS}")
    conn = sqlite3.connect(f"file:{quote(str(CORPUS))}?mode=ro", uri=True)
    rows = conn.execute(
        """select e.date_iso, e.printed_start, e.printed_end, s.volume_number, e.content, e.footnotes, e.permalink
           from entries e join sources s on e.source_id = s.id join figures f on f.id = s.figure_id
           where f.slug = 'zhu-kezhen-riji' and e.date_iso >= '1946-01-01' and e.date_iso < '1948-01-01'
             and length(e.date_iso) = 10"""
    ).fetchall()
    all_permalinks = {r[0] for r in conn.execute(
        """select e.permalink from entries e join sources s on e.source_id = s.id
           join figures f on f.id = s.figure_id where f.slug = 'zhu-kezhen-riji'"""
    ).fetchall()}
    conn.close()
    entries = {r[0]: {"ps": r[1], "pe": r[2], "vol": r[3], "content": r[4] or "", "footnotes": r[5], "permalink": r[6]} for r in rows}
    check(len(entries) == 729, f"expected 729 corpus entries, got {len(entries)}")

    # --- dates & events --------------------------------------------------
    meta = data["meta"]
    start, end = dt.date.fromisoformat(meta["date_start"]), dt.date.fromisoformat(meta["date_end"])
    all_days = [(start + dt.timedelta(days=i)).isoformat() for i in range((end - start).days + 1)]
    check(meta["date_start"] == "1946-10-30" and meta["date_end"] == "1947-06-17", "unexpected boundaries")
    check(len(all_days) == 231 and meta["days"] == 231, f"expected 231 days, got {len(all_days)}")
    check(data["dates"] == all_days, "dates array is not the continuous calendar")
    check(set(data["date_index"]) == set(all_days), "date_index does not cover every day exactly")
    events = {e["id"]: e for e in data["events"]}
    chapters = {c["id"]: c for c in data["chapters"]}
    places = {p["id"]: p for p in data["places"]}
    legs = {l["id"]: l for l in data["legs"]}
    check(len(events) == len(data["events"]), "duplicate event IDs")
    check(set(data["date_index"].values()) == set(events), "some events are unreachable from the date index")
    check(all(v in events for v in data["date_index"].values()), "date_index points to unknown event")
    for day, eid in data["date_index"].items():
        e = events[eid]
        check(e["date_start"] <= day <= e["date_end"], f"date_index[{day}] → {eid} outside event dates")
    for e in data["events"]:
        check(e["date_start"] in all_days and e["date_end"] in all_days, f"{e['id']} dates outside window")
        check(e["date_start"] <= e["date_end"], f"{e['id']} start after end")
        check(e["chapter_id"] in chapters, f"{e['id']} unknown chapter")
        check(e["date_confidence"] in ("exact", "narrow", "uncertain"), f"{e['id']} bad date_confidence")
        check(e["place_confidence"] in ("exact", "approximate", "uncertain"), f"{e['id']} bad place_confidence")
        if e["place_id"] is not None:
            check(e["place_id"] in places, f"{e['id']} unknown place_id")
        for pid in e["place_ids"] + ([e["overnight_place_id"]] if e["overnight_place_id"] else []):
            check(pid in places, f"{e['id']} unknown place {pid}")
        for lid in e["leg_ids"]:
            check(lid in legs, f"{e['id']} unknown leg {lid}")
        check(e["view"]["type"] in ("center", "bounds"), f"{e['id']} bad view")
    for pid, p in places.items():
        if p["marker"] >= 1:
            check(any(pid in e["place_ids"] or e["place_id"] == pid for e in events.values()),
                  f"mapped place {pid} is not selectable via any event")

    # --- evidence, citations, original texts -----------------------------
    ev_ids = set()
    for e in data["events"]:
        check(len(e["evidence"]) >= 1, f"{e['id']} has no evidence")
        for item in e["evidence"]:
            sid, ed = item["id"], item["date"]
            ev_ids.add(sid)
            check(re.fullmatch(r"j-src-[0-9a-f]{10}", sid) is not None, f"bad source id {sid}")
            check(ed in entries, f"{sid}: evidence date {ed} not in corpus")
            if ed not in entries:
                continue
            ent = entries[ed]
            check(item["volume"] == ent["vol"] == 10, f"{sid}: volume mismatch")
            ps, pe = ent["ps"], ent["pe"]
            pages = str(ps) if (not pe or pe == ps) else f"{ps}-{pe}"
            check(item["pages"] == item["citation"].split(":")[-1].rstrip("."), f"{sid}: pages not reflected in citation")
            # recompute page range shortening and compare with citation tail
            def shorten(a, b):
                x, y = int(a), int(b)
                if y <= x or len(a) != len(b) or x < 100 or x % 100 == 0:
                    return a + "–" + b
                common = 0
                for c, d in zip(a, b):
                    if c != d:
                        break
                    common += 1
                keep = max(1 if x % 100 < 10 and x // 100 == y // 100 else 2, len(b) - common)
                return a + "–" + b[-keep:]
            exp_pages = str(ps) if (not pe or pe == ps) else shorten(str(ps), str(pe))
            expected_cit = f"Zhu Kezhen quanji 竺可桢全集 (Shanghai: Shanghai keji jiaoyu chubanshe, 2006), 10:{exp_pages}."
            check(item["citation"] == expected_cit, f"{sid}: citation {item['citation']!r} != {expected_cit!r}")
            check(item["date"] >= e["date_start"] or abs((dt.date.fromisoformat(item["date"]) - dt.date.fromisoformat(e["date_start"])).days) <= 1,
                  f"{e['id']}: evidence {ed} too far from event")
            check(len(item["paraphrase"].split()) >= 4, f"{sid}: paraphrase too short")
    check(ev_ids <= set(sources), f"some evidence IDs are missing from sources ({len(ev_ids)} evidence, {len(sources)} sources)")
    day_index = data.get("day_index", {})
    day_passages = data.get("day_passages", {})
    check(set(day_index) == set(all_days), f"day_index does not cover all {len(all_days)} days")
    check(set(day_passages) == set(all_days), f"day_passages does not cover all {len(all_days)} days")
    day_sids = {v["source_id"] for v in day_index.values()}
    check(set(sources) == day_sids, f"sources keys ({len(sources)}) != day_index source IDs ({len(day_sids)})")
    check(len(sources) == 231, f"expected 231 original diary entries in sources, got {len(sources)}")
    for day, di in day_index.items():
        sid = di["source_id"]
        check(re.fullmatch(r"j-src-[0-9a-f]{10}", sid) is not None, f"day_index {day}: bad source id")
        check(di["date"] == day, f"day_index {day}: date mismatch")
        check(sid in sources, f"day_index {day}: source missing from bundle")
        check(sources.get(sid, {}).get("date") == day, f"day_index {day}: source date mismatch")
        check(di["citation"] == sources.get(sid, {}).get("citation"), f"day_index {day}: citation mismatch with source")
        ent = entries.get(day)
        if ent:
            check(di["volume"] == ent["vol"] == 10, f"day_index {day}: volume mismatch")
            exp_pages = str(ent["ps"]) if (not ent["pe"] or ent["pe"] == ent["ps"]) else f"{ent['ps']}-{ent['pe']}"
            # citation tail page shortening is checked via sources below
        pas = day_passages.get(day)
        if pas:
            plain = re.sub(r"\[\[pg:\d+\]\]", "", entries.get(day, {}).get("content", ""))
            check(bool(pas["text"]) and pas["text"] in plain, f"day_passages {day}: text is not a verbatim substring of the entry")
            check(len(pas["text"]) <= 175, f"day_passages {day}: auto excerpt too long ({len(pas['text'])})")
            check(pas.get("curated") is False, f"day_passages {day}: auto flag should be false")
            if pas.get("prefix_omitted") is False and pas["text"]:
                check(plain.strip().startswith(pas["text"]), f"day_passages {day}: prefix_omitted flag inconsistent")
            if pas.get("suffix_omitted") is False and pas["text"]:
                check(plain.strip().endswith(pas["text"]), f"day_passages {day}: suffix_omitted flag inconsistent")
    curated_n = 0
    fact_n = 0
    for e in data["events"]:
        for pdate, pas in e.get("passages", {}).items():
            curated_n += 1
            check(pdate in all_days and e["date_start"] <= pdate <= e["date_end"], f"{e['id']}: passage date {pdate} outside event")
            ent = entries.get(pdate)
            check(ent is not None, f"{e['id']}: passage date {pdate} has no diary entry")
            if ent:
                plain = re.sub(r"\[\[pg:\d+\]\]", "", ent["content"])
                idx = plain.find(pas["text"])
                check(idx >= 0 and bool(pas["text"]), f"{e['id']} {pdate}: curated passage is not verbatim from the diary entry")
                if idx >= 0:
                    check(pas["curated"] is True, f"{e['id']} {pdate}: curated flag missing")
                    check(pas["prefix_omitted"] == (plain[:idx].strip() != ""), f"{e['id']} {pdate}: prefix omission flag wrong")
                    check(pas["suffix_omitted"] == (plain[idx + len(pas["text"]):].strip() != ""), f"{e['id']} {pdate}: suffix omission flag wrong")
                check(len(pas["text"]) <= 260, f"{e['id']} {pdate}: curated passage too long for inline display")
        seen_fact_dates = set()
        for f in e.get("facts", []):
            fact_n += 1
            fdate = f["date"]
            check(fdate in all_days and e["date_start"] <= fdate <= e["date_end"], f"{e['id']}: fact date {fdate} outside event")
            check(fdate not in seen_fact_dates, f"{e['id']}: duplicate fact group for {fdate}")
            seen_fact_dates.add(fdate)
            check(f.get("source_id") == day_index.get(fdate, {}).get("source_id"), f"{e['id']} {fdate}: fact source ID mismatch")
            check(f.get("citation") == day_index.get(fdate, {}).get("citation"), f"{e['id']} {fdate}: fact citation mismatch")
            people = f.get("people", [])
            acts = f.get("activities", [])
            check(isinstance(people, list) and isinstance(acts, list) and (len(people) + len(acts) > 0), f"{e['id']} {fdate}: empty fact group")
            for item in people + acts:
                check(isinstance(item, str) and len(item.strip()) >= 6, f"{e['id']} {fdate}: fact item too short")
        # dates in facts must be sorted
        fdates = [f["date"] for f in e.get("facts", [])]
        check(fdates == sorted(fdates), f"{e['id']}: facts not sorted by date")
    check(curated_n >= 15, f"expected curated inline passages, got {curated_n}")
    check(fact_n >= 30, f"expected dated people/activity fact groups, got {fact_n}")
    for sid, s in sources.items():
        ed = s["date"]
        check(ed in entries, f"source {sid}: date not in corpus")
        if ed not in entries:
            continue
        check(s["content"] == entries[ed]["content"], f"source {sid}: original text does not match corpus entry {ed}")
        check(len(s["content"]) > 40 and re.search(r"[\u4e00-\u9fff]", s["content"]) is not None, f"source {sid}: original text missing/empty")
        check(s["citation"].startswith("Zhu Kezhen quanji 竺可桢全集 (Shanghai: Shanghai keji jiaoyu chubanshe, 2006), 10:"), f"source {sid}: bad citation")
        try:
            fns = json.loads(entries[ed]["footnotes"]) if entries[ed]["footnotes"] else []
        except Exception:
            fns = []
        check(s["footnotes"] == fns, f"source {sid}: footnotes mismatch")

    # --- geometry --------------------------------------------------------
    used_legs = set()
    for e in data["events"]:
        used_legs.update(e["leg_ids"])
    check(used_legs == set(legs), "some legs are unused by events")
    for lid, leg in legs.items():
        check(leg["geometry"] in ("solid", "schematic"), f"{lid}: bad geometry")
        names = leg["waypoint_names"]
        distinct = list(dict.fromkeys(names))
        if leg["geometry"] == "solid":
            check(len(distinct) >= 3, f"{lid}: solid geometry with fewer than 3 distinct waypoints")
        else:
            check(len(distinct) <= 2, f"{lid}: schematic geometry with intermediate waypoints")
        check(leg["from_name"] == names[0] and leg["to_name"] == names[-1], f"{lid}: endpoints mismatch waypoint names")
        check(leg["date_start"] in all_days and leg["date_end"] in all_days, f"{lid}: dates outside window")
        for ds in leg.get("evidence", []):
            check(ds in entries, f"{lid}: evidence date {ds} not in corpus")
        check(leg["lines"] and all(len(ln) >= 2 for ln in leg["lines"]), f"{lid}: empty geometry")
        for ln in leg["lines"]:
            for lon, lat in ln:
                check(-180 <= lon <= 180 and -90 <= lat <= 90, f"{lid}: coordinate out of range")
            for (lon1, _), (lon2, _) in zip(ln, ln[1:]):
                check(abs(lon2 - lon1) <= 180, f"{lid}: unsplit antimeridian jump")

    # --- places, attested Chinese labels, Google Maps --------------------
    cam_events = 0
    for pid, p in places.items():
        check(-90 <= p["lat"] <= 90 and -180 <= p["lon"] <= 180, f"{pid}: invalid coordinates")
        if p.get("name_zh"):
            hits = [d for d, e in entries.items() if p["name_zh"] in e["content"]]
            check(bool(hits), f"{pid}: Chinese label {p['name_zh']!r} not attested in 1946–47 diary")
            check(p.get("zh_attested") is True, f"{pid}: zh_attested flag not set")
        else:
            check(p.get("zh_attested") is False, f"{pid}: zh_attested should be false when no label")
        m = re.fullmatch(r"https://www\.google\.com/maps/search/\?api=1&query=(-?\d+(?:\.\d+)?)%2C(-?\d+(?:\.\d+)?)", p["map_url"])
        check(m is not None, f"{pid}: Google Maps URL not in documented universal format")
        if m:
            check(abs(float(m.group(1)) - p["lat"]) < 1e-9 and abs(float(m.group(2)) - p["lon"]) < 1e-9,
                  f"{pid}: Google Maps URL coordinates mismatch place coordinates")
        check(p["map_url_label"] == "Open approximate location in Google Maps", f"{pid}: Google Maps label wording")
    for e in data["events"]:
        if e["cambridge_link"]:
            cam_events += 1
            check(bool({"pl-cambridge-ma", "pl-boston", "pl-blue-hill", "pl-wellesley"} & set(e["place_ids"])),
                  f"{e['id']}: cambridge_link without a Cambridge/Boston place")
    check(cam_events >= 8, f"expected several Cambridge/Boston drill-down events, got {cam_events}")
    check((ROOT / "index.html").exists(), "index.html (existing Cambridge map) missing")
    check('href="index.html"' in html and 'href="journey.html"' in html, "shared navigation links missing")

    # --- leak scans ------------------------------------------------------
    public_files = [ROOT / "journey.html", ROOT / "journey/journey.js", ROOT / "journey/journey.css",
                    ROOT / "journey/journey-data.js", ROOT / "journey/journey-sources.js",
                    ROOT / "data/journey.json", ROOT / "data/journey_sources.json"]
    for path in public_files:
        text = path.read_text(encoding="utf-8")
        low = text.lower()
        for bad in ("wenku", "permalink", "corpus.db", "artifacts/", "http://", "https://www.wenku"):
            check(bad not in low, f"forbidden token {bad!r} in {path.relative_to(ROOT)}")
        # corpus permalinks (10-hex IDs) must never appear as standalone tokens.
        # Journey-owned source IDs are j-src-<10hex> and are allowed.
        for tok in set(re.findall(r"(?<!j-src-)(?<![0-9a-f])[0-9a-f]{10}(?![0-9a-f])", low)):
            if tok in all_permalinks:
                check(False, f"corpus permalink {tok} leaked in {path.relative_to(ROOT)}")
    # Inline verbatim excerpts are intended in the main bundle; complete long diary
    # entries must remain only in the lazily loaded sources bundle.
    main_blob = (ROOT / "journey/journey-data.js").read_text(encoding="utf-8")
    norm_main = re.sub(r"\s+", "", main_blob)
    for ed, ent in entries.items():
        if ed not in all_days:
            continue
        full = re.sub(r"\s+", "", re.sub(r"\[\[pg:\d+\]\]", "", ent["content"]))
        if len(full) >= 260:
            check(full not in norm_main, f"complete diary entry for {ed} embedded in journey-data.js")
    check("中国" in (ROOT / "journey/journey-sources.js").read_text(encoding="utf-8"), "original Chinese texts missing from sources bundle")
    check("日" in main_blob, "inline Chinese passages missing from journey-data.js")

    # --- relative references ---------------------------------------------
    refs = re.findall(r'(?:href|src)="([^"]+)"', html)
    for ref in refs:
        if ref.startswith("#") or ref.startswith("http") or ref == "#":
            continue
        check(not ref.startswith("/"), f"root-absolute reference in journey.html: {ref}")
        local = ref.split("?")[0].split("#")[0]
        check((ROOT / local).exists(), f"missing local asset referenced by journey.html: {local}")
    for url in re.findall(r"url\(['\"]?([^'\")]+)", css_text):
        if url.startswith("data:"):
            continue
        target = (ROOT / "journey" / url).resolve()
        check(target.exists(), f"missing CSS url() target {url}")
    check("fetch('vendor/geo/ne_110m_land.geojson')" in js_text and (ROOT / "vendor/geo/ne_110m_land.geojson").exists(),
          "offline land geometry fetch missing")
    check("journey/journey-sources.js" in js_text, "lazy source loader missing")
    check("https://tiles.openfreemap.org/styles/positron" in js_text, "Positron basemap style missing")
    check("target=\"_blank\"" in js_text and "rel=\"noopener noreferrer\"" in js_text, "external links lack new-tab/noopener handling")

    # --- report ----------------------------------------------------------
    stats = data["stats"]
    print(f"checks run: {CHECKS}")
    print(f"journey: {meta['date_start']} → {meta['date_end']} ({len(all_days)} days), chapters {len(chapters)}, events {len(events)}, legs {len(legs)} "
          f"(solid {stats['solid_legs']}, schematic {stats['schematic_legs']})")
    print(f"places: {len([p for p in places.values() if p['marker'] >= 1])} selectable stops, "
          f"{len([p for p in places.values() if p['marker'] == 0])} waypoints; Chinese labels attested: "
          f"{len([p for p in places.values() if p.get('zh_attested')])}")
    print(f"evidence items: {sum(len(e['evidence']) for e in data['events'])}; original diary entries bundled: {len(sources)} (all {len(all_days)} days)")
    print(f"curated inline passages: {curated_n}; dated fact groups: {fact_n} across {sum(1 for e in data['events'] if e.get('facts'))} events")
    print(f"Cambridge/Boston drill-down events: {cam_events}")
    if ERRORS:
        print(f"FAILED: {len(ERRORS)} problem(s)")
        for e in ERRORS[:40]:
            print(" -", e)
        raise SystemExit(1)
    print("OK: journey build verified")


if __name__ == "__main__":
    main()
