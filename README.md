# Coching Chu’s Cambridge

An interactive map of Cambridge and Boston-area addresses in **《竺可桢全集》** (*Zhu Kezhen quanji*), covering both the diary volumes and the letters/works volumes as one publication.

Published at **https://tianyuf.github.io/chus-cambridge/** via GitHub Pages.

## What the app does

- **71 places**: 38 Cambridge, 29 Boston, 4 nearby suburbs (Brookline, Waltham, Melrose, Milton).
- **Material 3** interface with area tabs showing the counts directly (`All 71`, `Cambridge 38`, `Boston 29`, `Nearby 4`).
- **MapLibre GL JS** map with:
  - **Positron** (OpenFreeMap, open-source vector tiles) as the default basemap;
  - **USGS Topo** as the optional second basemap.
- Search (normalizes common street abbreviations such as `Street` ↔ `St`), category filter chips, **sort by year** (oldest/newest first, by earliest or last mention), list navigation, marker clustering and an announced result count with an actionable empty state.
- **Chronology (primary): Chu’s documented presence**: `data/visits.json` curates explicit, evidence-backed visit/stay periods for every place, separate from source/mention dates. Default list/detail/timeline chronology uses these visit dates at source-supported precision (day, month, year, approximate range, multiple visits); places without a recorded visit show **Visit not documented**, and unresolved dates show **Visit date unknown**. Examples: 64 Oxford St leads with c. 1916–17 student lodging and shows the 1947-02-23 revisit separately; 331 Harvard St is the stay Feb 14–Mar 29, 1947; 27 Walker St separates earlier visits from the Mar 29–May 6, 1947 stay. 45 places have documented visits and 26 are address-book/correspondence/referral-only; those 26 remain visible in the default unfiltered view.
- **Chronology controls**: Visits by year is the default year picker/timeline (1915: 1, 1916: 2, 1917: 1, 1947: 45 places) and default sort is Visit date. A separate secondary **Mentions by year (research)** mode retains source-mention counts (1947: 56, 1948: 10). Both layer with area, category, search and sort.
- Place details show **Chu’s presence** first, then a secondary **Mentioned in sources** range and the citation list; person-view associated places also show Chu’s presence chronology for each place.
- **Shareable links** via URL fragments using stable place IDs (`#place/<id>`) and app-owned source IDs (`#source/src-…` or `#place/<id>/source/src-…`).
- **Geocoding precision**: street-/area-level geocodes (310 Garfield St, 10 Park Square, 65 Cedar Ave) are marked with a ring on the map and explained in place details; this is separate from historical/editorial location references.
- **About** page with attribution and GitHub repository link.
- Clicking a place opens a detail sheet with occupant/context, notes, and a unified **Sources** list. With a year selected, matching-year sources appear first and all other sources remain below.
- Every source entry can be read in full inside the app (an M3 dialog, fetched lazily from `data/entries.json`) with keyboard focus trapping, Escape-to-close, focus return, loading state and retry on fetch errors. The list, filters and reader keep working even if the map/WebGL fails to initialize.
- No external Wenku links and no Wenku permalink IDs in user-facing text or public exports; source IDs are app-owned stable hashes.
- All citations are **Chicago style**, generated from a hard-coded volume imprint table based on Wenku. Diary-volume citations omit the entry-date suffix. Works entries use hard-coded Chicago citations for the two letters cited.
- **No Diary / Works distinction in the interface**: all citations refer to 《竺可桢全集》.
- No “inferred” tags; the sources list combines full-text entries and location reference citations without status labels.
- **Normalized names**: Chinese individuals use `中文姓名 (Romanized name)`; Western names omit titles and role labels; organizations omit role/branch words. Corrected canonical forms include 卞学鐄 (Theodore Pian), 吴文泷, 张宝堃 (Pao-Kun Chang), and 郝守谦 (S. C. Ho).
- **Curated people index (`data/people.json`)**: 12 recurring people with stable IDs, verified Chinese forms, pinyin, historical romanizations and aliases. Search aliases include punctuation/spacing variants and work alongside area/category/year filters (e.g. 张宝堃 / Zhang Baokun / Pao-Kun Chang → 8 Irving Terrace, 12 Sumner Road, 2 Divinity Ave; 竺可桢 / 竺可楨 / Zhu Kezhen / Coching Chu → the same four places; 秦元勋 → 10 Mellen St and Apley Court). Indexed names in place details are clickable and open a person view listing associated places, relationships (resident, temporary resident, contact address, correspondence address, etc.) and reusing place details/reader navigation. Unindexed occupant labels remain plain text.
- **Open in Google Maps**: place details with valid coordinates include an ordinary external link to `https://www.google.com/maps/search/?api=1&query=LAT%2CLON` (approximate wording for street-/area-level points, no embedded API, state preserved in a new tab); unresolved records without coordinates hide the link.

## Files

| File | Purpose |
|---|---|
| `index.html` | Built single-page app (this is what GitHub Pages serves) |
| `about.html` | About page with attribution and GitHub repository link |
| `map_template.html` | Material 3 app template with placeholders for data and entries |
| `build_dataset.py` | Curated address list + regex matching against `~/code/wenku-web/artifacts/corpus.db`; writes `data/addresses.csv` and `data/entries.json` |
| `geocode.py` | Cached Nominatim geocoder; fills coordinates and writes `data/addresses.geojson` |
| `build_map.py` | Injects CSV columns into `map_template.html` → `index.html` (entries are fetched lazily, not embedded) |
| `data/addresses.csv` | One row per address: occupant, context, notes, coordinates, geocode precision, all matching source citations, location references |
| `data/entries.json` | Full text of all 86 unique cited entries, keyed by app-owned source ID |
| `data/people.json` | Curated people index: stable IDs, Chinese forms, pinyin, romanizations/aliases, curated place associations and relationships |
| `data/visits.json` | Curated Chu Kezhen presence chronology by place: documented periods with evidence, summary, and unresolved/not-documented statuses |
| `data/addresses.geojson` | GeoJSON version of the dataset |
| `data/geocode_cache.json` | Cached Nominatim responses |
| `vendor/maplibre-gl/` | MapLibre GL JS 4.7.1 (BSD-3-Clause) |
| `vendor/fonts/` | Locally hosted Roboto and Material Symbols fonts |

## Citations

- **Diary volumes (《竺可桢全集》 vols. 6–21)**: generated from a hard-coded volume imprint table:
  `Zhu Kezhen quanji 竺可桢全集 (Shanghai: Shanghai keji jiaoyu chubanshe, 2006), 10:381–82.`
- **Works volumes**: the two cited letters (675 Concord Ave., 2 Divinity Ave.) have hard-coded Wenku Chicago citations, both from vol. 24 (2013).
- Page ranges use Wenku’s Chicago shortening rules (`381–82`, `545–46`).
- Location verification references are stored in `location_sources_json` and rendered as Chicago-style website citations in the same Sources list, without any inferred/direct label.

## Rebuild locally

Requires Python 3 and access to `~/code/wenku-web/artifacts/corpus.db` (override with `WENKU_CORPUS`).

```bash
python3 build_dataset.py   # rewrites data/addresses.csv + data/entries.json from corpus.db
python3 geocode.py         # cached; rewrites data/addresses.geojson
python3 build_map.py       # rewrites index.html
```

For a quick local view:

```bash
python3 -m http.server 8766
# open http://127.0.0.1:8766/
```

## GitHub Pages

The repository is static and key-free. Deploy from the `main` branch root (or via GitHub Actions Pages workflow):

- Entry point: `index.html` at repository root.
- Relative paths work under `https://tianyuf.github.io/chus-cambridge/`.
- Runtime network requests: OpenFreeMap Positron tiles (`tiles.openfreemap.org`) and USGS Topo tiles (`basemap.nationalmap.gov`).
- Fonts and map libraries are vendored locally.
- No API keys, billing, backend, or build step is required on Pages.
- Deploy updates with a push to `main`; rebuild `index.html` and commit it.
