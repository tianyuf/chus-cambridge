#!/usr/bin/env python3
"""Geocode data/addresses.csv via OpenStreetMap Nominatim (cached, 1 req/s).

Writes latitude/longitude/geocode_label/geocode_precision back to the CSV and
produces data/addresses.geojson.
"""
from __future__ import annotations

import csv
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "data" / "addresses.csv"
CACHE_PATH = ROOT / "data" / "geocode_cache.json"
GEOJSON_PATH = ROOT / "data" / "addresses.geojson"
UA = "wenku-zhu-kezhen-address-map/0.1 (research project; local use)"
NOMINATIM = "https://nominatim.openstreetmap.org/search"


def load_cache() -> dict:
    if CACHE_PATH.exists():
        return json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    return {}


def save_cache(cache: dict) -> None:
    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")


def nominatim(query: str) -> list[dict]:
    params = urllib.parse.urlencode({
        "q": query,
        "format": "jsonv2",
        "addressdetails": "1",
        "limit": "5",
        "countrycodes": "us",
    })
    req = urllib.request.Request(f"{NOMINATIM}?{params}", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def city_of(result: dict) -> str:
    a = result.get("address", {})
    for key in ("city", "town", "village", "municipality", "hamlet"):
        if a.get(key):
            return a[key]
    return ""


def choose(results: list[dict], expected_city: str) -> dict | None:
    if not results:
        return None
    for r in results:
        if city_of(r).lower() == expected_city.lower():
            return r
    for r in results:
        if expected_city.lower() in r.get("display_name", "").lower():
            return r
    return results[0]


def main() -> None:
    with CSV_PATH.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
        fields = list(rows[0].keys())

    cache = load_cache()
    for i, row in enumerate(rows, 1):
        if row.get("manual_lat"):
            row["latitude"] = row["manual_lat"]
            row["longitude"] = row["manual_lon"]
            row["geocode_label"] = row["manual_label"]
            row["geocode_precision"] = row["manual_precision"]
            print(f"{i:2}/{len(rows)} {row['id']:28} {row['latitude']:>10} {row['longitude']:>11}  {row['geocode_precision']:8} {row['geocode_label'][:90]}")
            continue
        q = row["geocode_query"]
        if q not in cache:
            results = nominatim(q)
            cache[q] = results
            save_cache(cache)
            time.sleep(1.1)
        results = cache[q]
        best = choose(results, row["city"])
        if best is not None:
            got_city = city_of(best)
            if got_city and got_city.lower() != row["city"].lower():
                print(f"  WARNING: {row['id']} expected {row['city']}, got {got_city}: {best.get('display_name')}")
            row["latitude"] = best.get("lat", "")
            row["longitude"] = best.get("lon", "")
            row["geocode_label"] = best.get("display_name", "")
            # precision heuristics from OSM result type
            addresstype = best.get("addresstype", "")
            typ = best.get("type", "")
            label = best.get("display_name", "")
            import re as _re
            nums = _re.findall(r"\d+", row["address"])
            has_house_no = any(n in label for n in nums)
            if addresstype in ("suburb", "neighbourhood", "quarter", "city", "town", "square"):
                prec = "area"
            elif addresstype in ("road", "street", "residential"):
                prec = "street"
            elif addresstype in ("house", "building", "amenity", "shop", "leisure", "office", "tourism", "healthcare") or typ in ("house", "apartments", "dormitory"):
                prec = "building" if has_house_no else "street"
            else:
                prec = addresstype or typ or "unknown"
            row["geocode_precision"] = prec
        else:
            row["latitude"] = row["longitude"] = row["geocode_label"] = ""
            row["geocode_precision"] = "none"
        print(f"{i:2}/{len(rows)} {row['id']:28} {row['latitude']:>10} {row['longitude']:>11}  {row['geocode_precision']:8} {row['geocode_label'][:90]}")

    with CSV_PATH.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    # GeoJSON
    features = []
    for row in rows:
        if not row["latitude"] or not row["longitude"]:
            continue
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [float(row["longitude"]), float(row["latitude"]) ]},
            "properties": {k: v for k, v in row.items() if k not in ("latitude", "longitude", "sources_json", "location_sources_json", "visits_json", "manual_lat", "manual_lon", "manual_label", "manual_precision")} | {
                "sources": json.loads(row["sources_json"]) if row["sources_json"] else [],
                "location_sources": json.loads(row["location_sources_json"]) if row.get("location_sources_json") else [],
                "visits": json.loads(row["visits_json"]) if row.get("visits_json") else {},
            },
        })
    GEOJSON_PATH.write_text(json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {GEOJSON_PATH} ({len(features)} features)")


if __name__ == "__main__":
    main()
