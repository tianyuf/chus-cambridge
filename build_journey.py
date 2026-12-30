#!/usr/bin/env python3
"""Validate editorial journey content against the local diary corpus and build
the public Journey data + journey.html.

Reads (read-only):  ~/code/wenku-web/artifacts/corpus.db  (override WENKU_CORPUS)
Writes:             data/journey.json
                    journey/journey-data.js
                    journey.html   (from journey_template.html)

Checks performed here (fail loudly, exit 1):
  * every evidence item points to a real full-date diary entry of
    zhu-kezhen-riji inside the 1946–47 window; printed pages, volume and the
    Chicago-style citation are resolved from the corpus, never hand-typed;
  * every calendar date between the evidenced boundaries is mapped to exactly
    one primary event (stays cover the gaps between dated moves);
  * solid route geometry requires at least three distinct diary-attested
    waypoints; schematic geometry is allowed only for endpoints-only legs;
  * every Chinese place label is attested verbatim in the 1946–47 diary text;
  * no corpus permalink / entry ID / "wenku" URL leaks into public output;
  * no bulk diary text is copied into public output.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import re
import sqlite3
import sys
from pathlib import Path
from urllib.parse import quote

import journey_content as content

ROOT = Path(__file__).resolve().parent
CORPUS = Path(os.environ.get("WENKU_CORPUS", Path.home() / "code/wenku-web/artifacts/corpus.db"))
OUT_JSON = ROOT / "data" / "journey.json"
OUT_SOURCES_JSON = ROOT / "data" / "journey_sources.json"
OUT_JS = ROOT / "journey" / "journey-data.js"
OUT_SOURCES_JS = ROOT / "journey" / "journey-sources.js"
TEMPLATE = ROOT / "journey_template.html"
OUT_HTML = ROOT / "journey.html"

# ---------------------------------------------------------------------------
# Chicago citations for 《竺可桢全集》 (same imprint table and page-shortening
# rules as build_dataset.py; diary volumes 6–21).
# ---------------------------------------------------------------------------
PUBLISHER_PLACE = "Shanghai"
PUBLISHER_ROMAN = "Shanghai keji jiaoyu chubanshe"
VOLUME_YEARS = {
    1: "2004", 2: "2004", 3: "2004", 4: "2004", 5: "2005",
    6: "2005", 7: "2005", 8: "2006", 9: "2006", 10: "2006", 11: "2006",
    12: "2007", 13: "2007", 14: "2008", 15: None, 16: "2009", 17: "2009",
    18: "2010", 19: "2010", 20: "2011", 21: "2011",
}


def chicago_pages(pages: str) -> str:
    """Chicago 17, 9.61 page-range shortening (same as Wenku / build_dataset.py)."""
    def shorten(m):
        a, b = m.group(1), m.group(2)
        x, y = int(a), int(b)
        if y <= x or len(a) != len(b) or x < 100 or x % 100 == 0:
            return a + "–" + b
        common = 0
        for c, d in zip(a, b):
            if c != d:
                break
            common += 1
        keep = max(1 if x % 100 < 10 and x // 100 == y // 100 else 2, len(b) - common)
        if len(b) >= 4 and keep >= 3:
            keep = len(b)
        return a + "–" + b[-keep:]
    return re.sub(r"(\d+)[–-](\d+)", shorten, str(pages))


def page_range(ps, pe) -> str:
    if not ps:
        return ""
    if pe and str(pe) != str(ps):
        return chicago_pages(f"{ps}-{pe}")
    return str(ps)


def diary_citation(volume: int, ps, pe) -> str:
    year = VOLUME_YEARS.get(volume)
    year_txt = year if year else "n.d."
    imprint = f"{PUBLISHER_PLACE}: {PUBLISHER_ROMAN}, {year_txt}"
    pages = page_range(ps, pe)
    title = "Zhu Kezhen quanji 竺可桢全集"
    if pages:
        return f"{title} ({imprint}), {volume}:{pages}."
    return f"{title}, vol. {volume} ({imprint})."


def auto_excerpt(plain: str, limit: int = 150) -> dict:
    """Opening excerpt of a diary entry, cut at a sentence/paragraph boundary."""
    text = plain.strip()
    if len(text) <= limit:
        return {"text": text, "prefix_omitted": False, "suffix_omitted": False, "curated": False}
    cut = text[:limit]
    best = max(cut.rfind(ch) for ch in "。！？")
    if best >= 45:
        cut = cut[:best + 1]
    else:
        nl = cut.rfind("\n")
        cut = cut[:nl] if nl >= 45 else cut
    return {"text": cut.strip(), "prefix_omitted": False, "suffix_omitted": True, "curated": False}


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------
EARTH_KM = 6371.0


def _unit(lon: float, lat: float):
    lo, la = math.radians(lon), math.radians(lat)
    return (math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))


def gc_segment(a, b, step_km: float):
    """Great-circle points from a=[lon,lat] to b=[lon,lat] (inclusive)."""
    v1, v2 = _unit(*a), _unit(*b)
    dot = max(-1.0, min(1.0, sum(x * y for x, y in zip(v1, v2))))
    omega = math.acos(dot)
    if omega < 1e-9:
        return [list(a), list(b)]
    n = max(1, int(math.ceil(EARTH_KM * omega / step_km)))
    pts = []
    so = math.sin(omega)
    for i in range(n + 1):
        t = i / n
        wa = math.sin((1 - t) * omega) / so
        wb = math.sin(t * omega) / so
        x = wa * v1[0] + wb * v2[0]
        y = wa * v1[1] + wb * v2[1]
        z = wa * v1[2] + wb * v2[2]
        norm = math.sqrt(x * x + y * y + z * z)
        lon = math.degrees(math.atan2(y / norm, x / norm))
        lat = math.degrees(math.asin(max(-1.0, min(1.0, z / norm))))
        pts.append([round(lon, 4), round(lat, 4)])
    return pts


def split_antimeridian(points):
    lines = []
    cur = [points[0]]
    for p in points[1:]:
        prev = cur[-1]
        if abs(p[0] - prev[0]) > 180:
            if prev[0] > 0:  # eastbound across +180 → -180
                f = (180.0 - prev[0]) / ((p[0] + 360.0) - prev[0])
                lat = prev[1] + f * (p[1] - prev[1])
                cur.append([180.0, round(lat, 4)])
                lines.append(cur)
                cur = [[-180.0, round(lat, 4)], p]
            else:  # westbound across -180 → +180
                f = (-180.0 - prev[0]) / ((p[0] - 360.0) - prev[0])
                lat = prev[1] + f * (p[1] - prev[1])
                cur.append([-180.0, round(lat, 4)])
                lines.append(cur)
                cur = [[180.0, round(lat, 4)], p]
        else:
            cur.append(p)
    lines.append(cur)
    return [ln for ln in lines if len(ln) >= 2]


def leg_lines(waypoint_coords, solid: bool):
    step = 120.0 if solid else 450.0
    pts = []
    for a, b in zip(waypoint_coords, waypoint_coords[1:]):
        seg = gc_segment(a, b, step)
        if not pts:
            pts.extend(seg)
        else:
            pts.extend(seg[1:])
    return split_antimeridian(pts)


# ---------------------------------------------------------------------------
def fail(msg: str):
    print(f"ERROR: {msg}", file=sys.stderr)
    raise SystemExit(1)


def d(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


def load_corpus():
    if not CORPUS.exists():
        fail(f"corpus DB not found: {CORPUS} (set WENKU_CORPUS)")
    uri = f"file:{quote(str(CORPUS))}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    rows = conn.execute(
        """select e.date_iso, e.printed_start, e.printed_end, s.volume_number, e.content, e.footnotes
           from entries e join sources s on e.source_id = s.id
           join figures f on f.id = s.figure_id
           where f.slug = 'zhu-kezhen-riji' and e.date_iso >= '1946-01-01'
             and e.date_iso < '1948-01-01' and length(e.date_iso) = 10
           order by e.date_iso, e.entry_order"""
    ).fetchall()
    conn.close()
    entries = {}
    for date_iso, ps, pe, vol, text, footnotes in rows:
        if date_iso in entries:
            fail(f"duplicate full-date entry in corpus for {date_iso}")
        try:
            fns = json.loads(footnotes) if footnotes else []
        except Exception:
            fns = []
        entries[date_iso] = {"date": date_iso, "printed_start": ps, "printed_end": pe, "volume": vol,
                             "content": text or "", "footnotes": fns}
    if len(entries) != 729:
        fail(f"expected 729 full-date 1946–47 diary entries, found {len(entries)}")
    # all-entries content for Chinese label attestation
    return entries


def validate_place_label(place, entries):
    zh = place.get("name_zh")
    if not zh:
        return {"name_zh": "", "zh_attested": False, "zh_attested_date": None}
    hits = [dt_s for dt_s, e in entries.items() if zh in e["content"]]
    if not hits:
        fail(f"place {place['id']} Chinese label {zh!r} is not attested in any 1946–47 diary entry")
    return {"name_zh": zh, "zh_attested": True, "zh_attested_date": hits[0]}


def build(entries, check_only=False):
    meta = dict(content.META)
    start, end = d(meta["date_start"]), d(meta["date_end"])
    all_dates = [(start + dt.timedelta(days=i)).isoformat() for i in range((end - start).days + 1)]
    meta["days"] = len(all_dates)

    # ---- daily diary index, auto excerpts, full original-entry bundle ------
    # Every calendar day of the journey has a diary entry. day_index/day_passages
    # are public; full original texts go only into the lazily loaded sources bundle.
    day_index = {}
    day_passages = {}
    sources_bundle = {}
    for day in all_dates:
        ent = entries.get(day)
        if not ent:
            fail(f"no diary entry for journey day {day}")
        vol, ps, pe = ent["volume"], ent["printed_start"], ent["printed_end"]
        pages = page_range(ps, pe)
        cit = diary_citation(vol, ps, pe)
        sid = "j-src-" + hashlib.sha1(f"{vol}\x1f{pages}\x1f{day}".encode("utf-8")).hexdigest()[:10]
        day_index[day] = {"date": day, "source_id": sid, "citation": cit, "volume": vol, "pages": pages}
        plain = re.sub(r"\[\[pg:\d+\]\]", "", ent["content"])
        day_passages[day] = auto_excerpt(plain)
        sources_bundle[sid] = {
            "id": sid,
            "date": day,
            "printed": pages,
            "volume": vol,
            "citation": cit,
            "content": ent["content"],
            "footnotes": ent.get("footnotes", []),
        }

    # ---- places -----------------------------------------------------------
    raw_places = list(content.PLACES) + list(getattr(content, "EXTRA_WAYPOINTS", []))
    places = {}
    for p in raw_places:
        pid = p["id"]
        if pid in places:
            fail(f"duplicate place id {pid}")
        lat, lon = float(p["lat"]), float(p["lon"])
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            fail(f"place {pid} has invalid coordinates {lat},{lon}")
        q = dict(p)
        q["lat"], q["lon"] = round(lat, 4), round(lon, 4)
        q.update(validate_place_label(p, entries))
        q.setdefault("precision", "approximate")
        q.setdefault("note", "")
        q.setdefault("zoom", 9.6)
        q["map_url"] = f"https://www.google.com/maps/search/?api=1&query={q['lat']}%2C{q['lon']}"
        q["map_url_label"] = "Open approximate location in Google Maps"
        q["coordinate_note"] = (
            "Approximate locality-level pin; not an exact address."
            if q["precision"] == "approximate" else "City-level pin; not an exact address."
        )
        places[pid] = q

    # ---- legs -------------------------------------------------------------
    legs = {}
    for leg in content.LEGS:
        lid = leg["id"]
        if lid in legs:
            fail(f"duplicate leg id {lid}")
        wps = leg["waypoints"]
        if len(wps) < 2:
            fail(f"leg {lid} needs at least two waypoints")
        for w in wps:
            if w not in places:
                fail(f"leg {lid} references unknown waypoint {w}")
        distinct = list(dict.fromkeys(wps))
        geom = leg["geometry"]
        if geom == "solid" and len(distinct) < 3:
            fail(f"leg {lid}: solid geometry requires at least three distinct attested waypoints (has {len(distinct)})")
        if geom == "schematic" and len(distinct) > 2:
            fail(f"leg {lid}: schematic geometry is only for endpoints-only legs (has {len(distinct)} distinct waypoints)")
        if geom not in ("solid", "schematic"):
            fail(f"leg {lid}: bad geometry {geom}")
        for ds in (leg["date_start"], leg["date_end"]):
            if ds not in all_dates:
                fail(f"leg {lid}: date {ds} outside journey window")
        if d(leg["date_start"]) > d(leg["date_end"]):
            fail(f"leg {lid}: date_start after date_end")
        for evd in leg.get("evidence", []):
            if evd not in entries:
                fail(f"leg {lid}: evidence date {evd} not a diary entry")
            if evd not in all_dates:
                fail(f"leg {lid}: evidence date {evd} outside journey window")
        coords = [[places[w]["lon"], places[w]["lat"]] for w in wps]
        lines = leg_lines(coords, geom == "solid")
        q = dict(leg)
        q["from"] = wps[0]
        q["to"] = wps[-1]
        q["from_name"] = places[wps[0]]["name_en"]
        q["to_name"] = places[wps[-1]]["name_en"]
        q["lines"] = lines
        q["waypoint_names"] = [places[w]["name_en"] for w in wps]
        q["geometry_label"] = "solid: diary-attested waypoints" if geom == "solid" else "dashed: attested endpoints, path not recorded"
        q.pop("waypoints", None)
        legs[lid] = q

    # ---- chapters ---------------------------------------------------------
    chapters = []
    chapter_ids = set()
    for i, ch in enumerate(content.CHAPTERS, start=1):
        if ch["id"] in chapter_ids:
            fail(f"duplicate chapter id {ch['id']}")
        chapter_ids.add(ch["id"])
        q = dict(ch)
        q["order"] = i
        q["date_start"] = None
        q["date_end"] = None
        chapters.append(q)
    chapter_by_id = {c["id"]: c for c in chapters}

    # ---- events -----------------------------------------------------------
    events = []
    event_ids = set()
    used_legs = set()
    source_ids = {}
    evidence_total = 0
    for ev in content.EVENTS:
        eid = ev["id"]
        if eid in event_ids:
            fail(f"duplicate event id {eid}")
        event_ids.add(eid)
        if ev["chapter"] not in chapter_by_id:
            fail(f"event {eid}: unknown chapter {ev['chapter']}")
        ds, de = ev["date_start"], ev["date_end"]
        if ds not in all_dates or de not in all_dates:
            fail(f"event {eid}: dates outside journey window")
        if d(ds) > d(de):
            fail(f"event {eid}: date_start after date_end")
        if ev["kind"] not in ("travel", "stay", "excursion", "crossing", "stop", "port-call"):
            fail(f"event {eid}: bad kind {ev['kind']}")
        if ev["date_confidence"] not in ("exact", "narrow", "uncertain"):
            fail(f"event {eid}: bad date_confidence")
        if ev["place_confidence"] not in ("exact", "approximate", "uncertain"):
            fail(f"event {eid}: bad place_confidence")
        pid = ev.get("place_id")
        if pid is not None and pid not in places:
            fail(f"event {eid}: unknown place_id {pid}")
        for p in ev.get("place_ids", []):
            if p not in places:
                fail(f"event {eid}: unknown place_ids member {p}")
        if ev.get("overnight_place_id") and ev["overnight_place_id"] not in places:
            fail(f"event {eid}: unknown overnight_place_id")
        for lid in ev.get("leg_ids", []):
            if lid not in legs:
                fail(f"event {eid}: unknown leg {lid}")
            used_legs.add(lid)
        evid_list = []
        if not ev.get("evidence"):
            fail(f"event {eid}: has no evidence")
        for item in ev["evidence"]:
            ed = item["date"]
            if ed not in entries:
                fail(f"event {eid}: evidence date {ed} not a full-date 1946–47 diary entry")
            if not (ds <= ed <= de) and not (
                # arrival/departure anchors may sit on the adjacent day of an overnight move
                abs((d(ed) - d(ds)).days) <= 1 or abs((d(ed) - d(de)).days) <= 1
            ):
                fail(f"event {eid}: evidence date {ed} is not within or adjacent to event dates")
            e = entries[ed]
            vol, ps, pe = e["volume"], e["printed_start"], e["printed_end"]
            pages = page_range(ps, pe)
            sid = "j-src-" + hashlib.sha1(f"{vol}\x1f{pages}\x1f{ed}".encode("utf-8")).hexdigest()[:10]
            if sid in source_ids and source_ids[sid] != (ed, pages):
                fail(f"source id collision {sid}")
            source_ids[sid] = (ed, pages)
            cit = diary_citation(vol, ps, pe)
            if not re.fullmatch(r"Zhu Kezhen quanji 竺可桢全集 \(Shanghai: Shanghai keji jiaoyu chubanshe, \d{4}\), \d+:[\d–]+\.", cit):
                fail(f"unexpected citation form: {cit}")
            evid_list.append({
                "id": sid,
                "date": ed,
                "citation": cit,
                "volume": vol,
                "pages": pages,
                "paraphrase": item["paraphrase"],
                "confidence": item.get("confidence", "exact"),
            })
            if day_index[ed]["source_id"] != sid:
                fail(f"event {eid}: evidence source ID for {ed} differs from day index")
            evidence_total += 1
        # curated verbatim passages (anchors resolved against the entry text)
        passages = {}
        for pspec in ev.get("passages", []):
            pdate = pspec.get("date")
            if pdate not in day_index or not (ds <= pdate <= de):
                fail(f"event {eid}: passage date {pdate} outside event dates or window")
            plain = re.sub(r"\[\[pg:\d+\]\]", "", entries[pdate]["content"])
            start_a, end_a = pspec.get("start", ""), pspec.get("end", "")
            if not start_a or not end_a:
                fail(f"event {eid}: passage for {pdate} needs start and end anchors")
            ia = plain.find(start_a)
            if ia < 0:
                fail(f"event {eid}: passage start anchor not found in {pdate}: {start_a!r}")
            ib = plain.find(end_a, ia)
            if ib < 0:
                fail(f"event {eid}: passage end anchor not found in {pdate}: {end_a!r}")
            passages[pdate] = {
                "text": plain[ia:ib + len(end_a)].strip(),
                "prefix_omitted": plain[:ia].strip() != "",
                "suffix_omitted": plain[ib + len(end_a):].strip() != "",
                "curated": True,
            }
        # dated people/activities facts; source link resolves to that day's diary entry
        facts = []
        for fspec in ev.get("facts", []):
            fdate = fspec.get("date")
            if fdate not in day_index or not (ds <= fdate <= de):
                fail(f"event {eid}: fact date {fdate} outside event dates or window")
            people = [str(x).strip() for x in fspec.get("people", []) if str(x).strip()]
            acts = [str(x).strip() for x in fspec.get("activities", []) if str(x).strip()]
            if not people and not acts:
                fail(f"event {eid}: fact for {fdate} is empty")
            facts.append({
                "date": fdate,
                "source_id": day_index[fdate]["source_id"],
                "citation": day_index[fdate]["citation"],
                "people": people,
                "activities": acts,
            })
        facts.sort(key=lambda x: x["date"])
        q = {
            "id": eid,
            "chapter_id": ev["chapter"],
            "kind": ev["kind"],
            "title": ev["title"],
            "date_start": ds,
            "date_end": de,
            "place_id": pid,
            "place_ids": list(ev.get("place_ids", [])),
            "leg_ids": list(ev.get("leg_ids", [])),
            "overnight_place_id": ev.get("overnight_place_id"),
            "date_confidence": ev["date_confidence"],
            "place_confidence": ev["place_confidence"],
            "summary": ev["summary"],
            "evidence": evid_list,
            "passages": passages,
            "facts": facts,
            "gaps": list(ev.get("gaps", [])),
            "highlight_leg": bool(ev.get("highlight_leg", False)),
        }
        # Cambridge/Boston drill-down flag
        cam_ids = {"pl-cambridge-ma", "pl-boston", "pl-blue-hill", "pl-wellesley"}
        q["cambridge_link"] = bool(ev.get("cambridge_link")) or bool(cam_ids & set(q["place_ids"]))
        # view
        if ev.get("view"):
            v = ev["view"]
            lon, lat = float(v["center"][0]), float(v["center"][1])
            if not (-180 <= lon <= 180 and -90 <= lat <= 90):
                fail(f"event {eid}: bad view centre")
            q["view"] = {"type": "center", "center": [round(lon, 4), round(lat, 4)], "zoom": float(v["zoom"])}
        elif q["leg_ids"]:
            xs, ys = [], []
            for lid in q["leg_ids"]:
                for ln in legs[lid]["lines"]:
                    for lon, lat in ln:
                        xs.append(lon); ys.append(lat)
            if max(xs) - min(xs) > 180:
                fail(f"event {eid}: leg bounds cross the antimeridian; supply an explicit view")
            q["view"] = {"type": "bounds", "bounds": [[round(min(xs), 4), round(min(ys), 4)], [round(max(xs), 4), round(max(ys), 4)]]}
        elif pid:
            pl = places[pid]
            q["view"] = {"type": "center", "center": [pl["lon"], pl["lat"]], "zoom": pl["zoom"]}
        else:
            fail(f"event {eid}: no view, legs or place")
        events.append(q)

    for lid in legs:
        if lid not in used_legs:
            fail(f"leg {lid} is not referenced by any event")

    # every map marker must belong to at least one event (so clicking it can select a dated record)
    placed_ids = set()
    for e in events:
        placed_ids.update(e["place_ids"])
        if e["place_id"]:
            placed_ids.add(e["place_id"])
    for p in places.values():
        if p["marker"] >= 1 and p["id"] not in placed_ids:
            fail(f"mapped place {p['id']} is not referenced by any event place_ids; it would not be selectable with a date")

    # chapter date ranges from their events
    for c in chapters:
        evs = [e for e in events if e["chapter_id"] == c["id"]]
        if not evs:
            fail(f"chapter {c['id']} has no events")
        c["date_start"] = min(e["date_start"] for e in evs)
        c["date_end"] = max(e["date_end"] for e in evs)
        c["n_events"] = len(evs)

    # ---- date index: exactly one primary event per calendar day ------------
    date_index = {}
    for day in all_dates:
        covering = [e for e in events if e["date_start"] <= day <= e["date_end"]]
        if not covering:
            fail(f"no event covers {day}")
        non_stay = [e for e in covering if e["kind"] != "stay"]
        if len(non_stay) > 1:
            fail(f"multiple non-stay events cover {day}: {[e['id'] for e in non_stay]}")
        covering.sort(key=lambda e: (e["kind"] == "stay", e["date_start"], e["id"]))
        date_index[day] = covering[0]["id"]
    # every event must be reachable on at least one day
    for e in events:
        days = [day for day, eid in date_index.items() if eid == e["id"]]
        if not days:
            fail(f"event {e['id']} is shadowed on every date and unreachable")
        e["primary_dates"] = [days[0], days[-1]]

    # ---- public bundle -----------------------------------------------------
    data = {
        "meta": meta,
        "chapters": [dict(c) for c in chapters],
        "places": list(places.values()),
        "legs": list(legs.values()),
        "events": events,
        "date_index": date_index,
        "day_index": day_index,
        "day_passages": day_passages,
        "dates": all_dates,
        "stats": {
            "chapters": len(chapters),
            "events": len(events),
            "legs": len(legs),
            "solid_legs": sum(1 for l in legs.values() if l["geometry"] == "solid"),
            "schematic_legs": sum(1 for l in legs.values() if l["geometry"] == "schematic"),
            "places": sum(1 for p in places.values() if p["marker"] >= 1),
            "waypoints": sum(1 for p in places.values() if p["marker"] == 0),
            "evidence_items": evidence_total,
            "original_entries": len(sources_bundle),
            "days": len(all_dates),
            "curated_passages": sum(1 for e in events for p in e["passages"].values() if p.get("curated")),
            "events_with_facts": sum(1 for e in events if e["facts"]),
            "fact_entries": sum(len(e["facts"]) for e in events),
        },
    }
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":"))

    # ---- leak / bulk-text guards ------------------------------------------
    lowered = blob.lower()
    for bad in ("permalink", "wenku", "corpus.db", "artifacts/", "/entries/", "entry_id"):
        if bad in lowered:
            fail(f"forbidden token {bad!r} found in public journey data")
    # Inline verbatim passages (curated excerpts + auto opening excerpts) are intended in the
    # main bundle, but complete diary entries must stay in the separate sources bundle.
    norm_blob = re.sub(r"\s+", "", blob)
    for date_iso in all_dates:
        full = re.sub(r"\s+", "", re.sub(r"\[\[pg:\d+\]\]", "", entries[date_iso]["content"]))
        if len(full) >= 260 and full in norm_blob:
            fail(f"full diary entry for {date_iso} embedded in main journey data")
    for day, pas in day_passages.items():
        plain = re.sub(r"\[\[pg:\d+\]\]", "", entries[day]["content"])
        if pas["text"] and pas["text"] not in plain:
            fail(f"auto excerpt for {day} is not verbatim")
        if len(pas["text"]) > 175:
            fail(f"auto excerpt for {day} is too long ({len(pas['text'])})")
    for e in events:
        for pdate, pas in e["passages"].items():
            plain = re.sub(r"\[\[pg:\d+\]\]", "", entries[pdate]["content"])
            if not pas["text"] or pas["text"] not in plain:
                fail(f"curated passage for {e['id']} on {pdate} is not verbatim")
            if len(pas["text"]) > 260:
                fail(f"curated passage for {e['id']} on {pdate} is too long ({len(pas['text'])})")
        for f in e["facts"]:
            if f["source_id"] != day_index[f["date"]]["source_id"]:
                fail(f"fact source mismatch for {e['id']} on {f['date']}")

    sources_list = [sources_bundle[k] for k in sorted(sources_bundle, key=lambda s: (sources_bundle[s]["date"], s))]
    return data, blob, sources_list, len(entries)


def write_outputs(data, blob, sources_list, entries_count):
    sources_map = {s["id"]: s for s in sources_list}
    sources_blob = json.dumps(sources_map, ensure_ascii=False, separators=(",", ":"))
    lowered_sources = sources_blob.lower()
    for bad in ("permalink", "wenku", "corpus.db", "artifacts/", "entry_id"):
        if bad in lowered_sources:
            fail(f"forbidden token {bad!r} found in public journey sources")
    asset_bytes = b""
    for rel in ("journey/journey.css", "journey/journey.js", "journey_template.html"):
        p = ROOT / rel
        if p.exists():
            asset_bytes += p.read_bytes()
    version = hashlib.sha1(blob.encode("utf-8") + sources_blob.encode("utf-8") + asset_bytes).hexdigest()[:10]
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JS.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    OUT_SOURCES_JSON.write_text(json.dumps(sources_map, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    OUT_JS.write_text(
        "/* Generated by build_journey.py — do not edit. Public journey data; no corpus IDs or URLs. */\n"
        f"window.JOURNEY_DATA = {blob};\n",
        encoding="utf-8",
    )
    OUT_SOURCES_JS.write_text(
        "/* Generated by build_journey.py — do not edit. Original diary entries cited by the journey,\n"
        "   keyed by journey-owned source IDs (j-src-…). No corpus IDs or URLs. */\n"
        f"window.JOURNEY_SOURCES = {sources_blob};\n",
        encoding="utf-8",
    )
    if not TEMPLATE.exists():
        fail(f"missing template {TEMPLATE.name}")
    html = TEMPLATE.read_text(encoding="utf-8")
    if "__VERSION__" not in html:
        fail("journey_template.html has no __VERSION__ placeholder")
    html = html.replace("__VERSION__", version)
    OUT_HTML.write_text(html, encoding="utf-8")
    # final leak scan over generated text files (corpus IDs/URLs only; original
    # diary text is intentionally present in journey-sources.js)
    for path in (OUT_JSON, OUT_SOURCES_JSON, OUT_JS, OUT_SOURCES_JS, OUT_HTML):
        text = path.read_text(encoding="utf-8").lower()
        for bad in ("wenku", "permalink", "corpus.db"):
            if bad in text:
                fail(f"forbidden token {bad!r} in generated {path.name}")
    print(f"wrote {OUT_JSON.relative_to(ROOT)} ({OUT_JSON.stat().st_size:,} bytes)")
    print(f"wrote {OUT_SOURCES_JSON.relative_to(ROOT)} ({OUT_SOURCES_JSON.stat().st_size:,} bytes, {len(sources_list)} original entries)")
    print(f"wrote {OUT_JS.relative_to(ROOT)} ({OUT_JS.stat().st_size:,} bytes)")
    print(f"wrote {OUT_SOURCES_JS.relative_to(ROOT)} ({OUT_SOURCES_JS.stat().st_size:,} bytes)")
    print(f"wrote {OUT_HTML.relative_to(ROOT)} ({OUT_HTML.stat().st_size:,} bytes, version {version})")
    return version


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="validate only; do not write files")
    args = ap.parse_args()
    entries = load_corpus()
    data, blob, sources_list, n_entries = build(entries, check_only=args.check)
    s = data["stats"]
    print(f"corpus: {n_entries} full-date entries (1946–47), {len(entries)} loaded")
    print(f"journey: {data['meta']['date_start']} → {data['meta']['date_end']} ({s['days']} days)")
    print(f"chapters: {s['chapters']}, events: {s['events']}, legs: {s['legs']} (solid {s['solid_legs']}, schematic {s['schematic_legs']})")
    print(f"places: {s['places']} mapped stops, {s['waypoints']} route waypoints; evidence items: {s['evidence_items']}")
    print(f"original diary entries bundled (all journey days): {len(sources_list)}; "
          f"curated passages: {s['curated_passages']}; events with dated facts: {s['events_with_facts']} ({s['fact_entries']} fact entries)")
    print(f"events: {', '.join(e['id'] for e in data['events'][:3])} … {data['events'][-1]['id']}")
    if not args.check:
        write_outputs(data, blob, sources_list, n_entries)
    else:
        print("check only: OK (no files written)")


if __name__ == "__main__":
    main()
