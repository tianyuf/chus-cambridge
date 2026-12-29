#!/usr/bin/env python3
"""Inject data/addresses.csv into map_template.html -> index.html.

data/entries.json is intentionally NOT embedded: the source reader fetches it
lazily so initial HTML stays small and the list/reader work independently of
the map.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "data" / "addresses.csv"
PEOPLE_PATH = ROOT / "data" / "people.json"
TEMPLATE = ROOT / "map_template.html"
OUTS = [ROOT / "index.html"]


def parse_coord(value):
    try:
        n = float(value)
    except (TypeError, ValueError):
        return None
    return n if math.isfinite(n) else None


def main() -> None:
    with CSV_PATH.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))

    data = []
    for r in rows:
        try:
            sources = json.loads(r.get("sources_json") or "[]")
        except Exception:
            sources = []
        try:
            loc_sources = json.loads(r.get("location_sources_json") or "[]")
        except Exception:
            loc_sources = []
        try:
            visits = json.loads(r.get("visits_json") or "{}")
        except Exception:
            visits = {}
        data.append({
            "id": r["id"], "address": r["address"], "city": r["city"],
            "area": r["area"], "type": r["type"],
            "occupant": r.get("occupant", ""), "context": r.get("context", ""),
            "notes": r.get("notes", ""),
            "lat": parse_coord(r.get("latitude")), "lon": parse_coord(r.get("longitude")),
            "geocode_precision": r.get("geocode_precision") or "building",
            "geocode_label": r.get("geocode_label") or "",
            "first_date": r.get("first_date", ""), "last_date": r.get("last_date", ""),
            "n_entries": int(r.get("n_entries") or len(sources)),
            "sources": sources,
            "location_sources": loc_sources,
            "visits": visits,
        })

    people = json.loads(PEOPLE_PATH.read_text(encoding="utf-8"))
    by_id = {r["id"]: r for r in data}
    for person in people:
        for assoc in person.get("associations", []):
            row = by_id.get(assoc.get("placeId"))
            if row is None:
                raise SystemExit(f"Unknown placeId {assoc.get('placeId')} for {person['id']}")
            link_text = assoc.get("linkText")
            if link_text and link_text not in row["occupant"]:
                raise SystemExit(f"linkText {link_text!r} not found in occupant of {row['id']}")

    def js(obj):
        return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    html = TEMPLATE.read_text(encoding="utf-8")
    html = html.replace("/*__DATA__*/[]", js(data))
    html = html.replace("/*__PEOPLE__*/[]", js(people))
    for out in OUTS:
        out.write_text(html, encoding="utf-8")
    print(f"wrote {', '.join(p.name for p in OUTS)} ({len(data)} addresses, {len(html):,} bytes)")


if __name__ == "__main__":
    main()
