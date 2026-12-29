#!/usr/bin/env python3
"""Inject data/addresses.csv into map_template.html -> index.html.

data/entries.json is intentionally NOT embedded: the source reader fetches it
lazily so initial HTML stays small and the list/reader work independently of
the map.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "data" / "addresses.csv"
TEMPLATE = ROOT / "map_template.html"
OUTS = [ROOT / "index.html"]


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
        data.append({
            "id": r["id"], "address": r["address"], "city": r["city"],
            "area": r["area"], "type": r["type"],
            "occupant": r.get("occupant", ""), "context": r.get("context", ""),
            "notes": r.get("notes", ""),
            "lat": float(r["latitude"]), "lon": float(r["longitude"]),
            "geocode_precision": r.get("geocode_precision") or "building",
            "geocode_label": r.get("geocode_label") or "",
            "first_date": r.get("first_date", ""), "last_date": r.get("last_date", ""),
            "n_entries": int(r.get("n_entries") or len(sources)),
            "sources": sources,
            "location_sources": loc_sources,
        })

    def js(obj):
        return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    html = TEMPLATE.read_text(encoding="utf-8")
    html = html.replace("/*__DATA__*/[]", js(data))
    for out in OUTS:
        out.write_text(html, encoding="utf-8")
    print(f"wrote {', '.join(p.name for p in OUTS)} ({len(data)} addresses, {len(html):,} bytes)")


if __name__ == "__main__":
    main()
