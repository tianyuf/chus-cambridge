#!/usr/bin/env python3
"""Inject data/addresses.csv + data/entries.json into map_template.html -> index.html / map.html."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "data" / "addresses.csv"
ENTRIES_PATH = ROOT / "data" / "entries.json"
TEMPLATE = ROOT / "map_template.html"
OUTS = [ROOT / "index.html"]


def main() -> None:
    with CSV_PATH.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    entries = json.loads(ENTRIES_PATH.read_text(encoding="utf-8"))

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
            "first_date": r.get("first_date", ""), "last_date": r.get("last_date", ""),
            "n_entries": int(r.get("n_entries") or len(sources)),
            "sources": sources,
            "location_sources": loc_sources,
        })

    def js(obj):
        return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    html = TEMPLATE.read_text(encoding="utf-8")
    html = html.replace("/*__DATA__*/[]", js(data))
    html = html.replace("/*__ENTRIES__*/{}", js(entries))
    for out in OUTS:
        out.write_text(html, encoding="utf-8")
    print(f"wrote {', '.join(p.name for p in OUTS)} ({len(data)} addresses, {len(entries)} entries, {len(html):,} bytes)")


if __name__ == "__main__":
    main()
