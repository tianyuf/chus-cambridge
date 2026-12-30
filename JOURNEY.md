# Coching Chu’s Journey to the West · 1946–47

A standalone, static **Journey** view for the site. It reconstructs Zhu Kezhen’s
(Coching Chu’s) documented trip from Hangzhou to Paris, London, Cambridge
(Massachusetts), across the United States and home across the Pacific, using only
the local read-only diary corpus (`figures.slug = 'zhu-kezhen-riji'`).

`journey.html` is a temporary development entry point. The page already follows
the Cambridge app’s header pattern, type, palette and navigation structure
(**Journey / Cambridge & Boston**) so the coordinating session can mount it under
a shared shell or link it from `index.html`.

## Files

| File | Purpose |
|---|---|
| `journey.html` | Built Journey page (static, relative paths, GitHub Pages compatible) |
| `journey_template.html` | Source template for `journey.html` (`__VERSION__` cache-bust token) |
| `journey/journey.css` | Isolated Journey styles (reuses Material tokens + local fonts) |
| `journey/journey.js` | Scrubber, itinerary, evidence card, MapLibre map, offline SVG map, original-text reader, URL state |
| `journey/journey-data.js` | Generated public journey data (`window.JOURNEY_DATA`) |
| `journey/journey-sources.js` | Generated original Chinese diary entries cited, lazily loaded (`window.JOURNEY_SOURCES`) |
| `journey_content.py` | Editorial source: chapters, places, legs, events, paraphrases, per-item confidence, gaps |
| `build_journey.py` | Validates content against the corpus and writes data + `journey.html` |
| `validate_journey.py` | Independent static verification of the built files against the corpus |
| `data/journey.json`, `data/journey_sources.json` | Public data exports mirroring the two JS bundles |
| `vendor/geo/ne_110m_land.geojson` | Natural Earth 1:110m land (public domain, simplified coords) for the offline SVG map |
| `vendor/fonts/`, `vendor/maplibre-gl/` | Existing vendored assets (unchanged) |

No existing Cambridge file (`index.html`, `map_template.html`, `build_map.py`,
`about.html`, `data/addresses.*`, `data/entries.json`) was edited.

## Rebuild and validate

Requires Python 3 and the read-only corpus at
`~/code/wenku-web/artifacts/corpus.db` (override with `WENKU_CORPUS`).

```bash
python3 build_journey.py        # validates + rewrites data/journey*.json, journey/*.js, journey.html
python3 build_journey.py --check  # validate without writing
python3 validate_journey.py     # independent verification of built outputs against corpus
python3 -m http.server 8771     # then open http://127.0.0.1:8771/journey.html
```

`build_journey.py` fails loudly if an evidence date is missing from the corpus,
a citation/page range cannot be derived, a solid leg has fewer than three
distinct attested waypoints, a schematic leg has intermediate waypoints, a
Chinese place label is not attested in the 1946–47 diary text, a mapped stop is
not selectable by date, a calendar day has no event, or forbidden tokens
(Wenku, permalinks, corpus paths) appear in public output.

## Evidenced boundaries

- **Departure: 30 October 1946.** The entry heading reads “Hangzhou to Shanghai”;
  Chu took the 4 p.m. train from Hangzhou, reached Shanghai North Station at
  8 p.m. and boarded a 10:20 p.m. sleeper that reached Nanjing before 8 a.m. on
  31 October.
- **Return: 17 June 1947.** He took the 4 p.m. train from Shanghai North Station
  and reached Hangzhou at 8 p.m.
- The window is therefore **231 calendar days**. Every day maps to exactly one
  primary event: dated moves, excursions, crossings and port calls take
  precedence over the surrounding stay; stays carry the days between moves.
- Earlier diary mentions of Paris, London, New York or San Francisco (plans,
  reading notes, letters, recollections) are **not** treated as travel. The
  pre-departure plan of 31 October (flying via India straight to Marseille) is
  recorded only as a superseded plan.

## Stop coverage (city level)

- **Europe outbound:** Hangzhou → Shanghai (rail) → Nanjing (rail sleeper via
  Zhenjiang West); Nanjing → Hankou (Wuchang airfield stop) → Kunming (CNAC);
  Kunming → Bhamo (stop) → Calcutta (CNAC); Calcutta → Bolpur/Santiniketan →
  Calcutta (East Indian Railway); Calcutta → Delhi (airport stop) → Karachi
  (BOAC); Karachi → Basra (stop) → Cairo (BOAC); Cairo → Castel Benito
  (Tripoli) → Marseille (BOAC, overflying southern Sardinia); Marseille →
  Valence → Lyon → Dijon → Paris (rail).
- **Paris and UNESCO:** 13 November–16 December 1946 at the Hotel George V;
  UNESCO General Conference at the Sorbonne; Barbizon/Fontainebleau excursion
  on 8 December.
- **Switzerland and London:** Paris → Dijon → Geneva (night train); Geneva →
  Lausanne → Bern → Zürich → Chur → St. Moritz; St. Moritz → Chur → Zürich →
  Bern; Jungfraujoch day excursion; Bern → Lausanne → Geneva → Paris; Paris →
  Amiens → Abbeville → Calais → Dover → London (Golden Arrow + ferry).
- **England:** London → Crewe → Hartford → Abbots Moss Cottage, Cheshire
  (Christmas); return to London; day visits to Oxford (7 Jan), Cambridge,
  England (10–11 Jan), Dunstable (14 Jan), Harrow (15 Jan), Garston (16 Jan)
  and Watford (17 Jan); London → Southampton and boarding S.S. John Ericsson.
- **Atlantic and New York:** S.S. John Ericsson 20–29 January with noon fixes
  for 22–28 January; New York City 29 January–13 February; Princeton day trip
  (3 February).
- **Cambridge, Massachusetts:** 13 February–6 May 1947 (83 days); arr. Boston
  South Station by Pullman Yankee Clipper; Blue Hill (15 Feb), Worcester (4,
  13–14 and 31 Mar) and Wellesley (19 Mar) excursions.
- **American tour:** Cambridge → East Hartford → New Haven → New York (car);
  New York → Camden (car); Camden → Philadelphia → Wilmington → Baltimore →
  Washington, D.C. (car); Washington → Pittsburgh (night train); Pittsburgh →
  Detroit → Lansing/East Lansing; East Lansing → Chicago; Chicago → Madison;
  Madison → Chicago → Champaign–Urbana; Champaign → Chicago; Chicago → Lincoln
  → Omaha → Denver (Denver Zephyr); Denver/Boulder; Denver → Ogden → Winnemucca
  → Lovelock → Sparks → Reno → Berkeley (Union Pacific); ferry to San Francisco.
- **Pacific and return:** San Francisco 23–30 May; S.S. General Gordon 30 May–16
  June with noon fixes 31 May–12 June; Honolulu shore visit (4 June); Yokohama
  and Tokyo shore visit (13 June); Kobe port call (14 June); Shanghai arrival
  (16 June); Shanghai → Hangzhou by rail (17 June).

Counts: 7 chapters, 69 events, 51 legs (29 solid, 22 schematic), 59 selectable
stops, 53 route waypoints, 128 evidence items drawing on 106 unique original
diary entries.

## Editorial and citation rules

- **Presence/travel dates are primary.** Event dates are when Chu was documented
  at a place or in transit, at day precision as stated in the diary. Each
  evidence card separately shows its own diary-entry date (the citation date)
  and flags it when it falls outside the event’s documented span (for example
  the 21 January day-at-sea report cited alongside the 20 January sailing).
- **Original text + paraphrase + citation.** Each evidence card shows the diary
  date, a concise editorial paraphrase and the Chicago-style citation resolved
  from the corpus (imprint table and page-range shortening from
  `build_dataset.py`; diary volume 10, 2006). A **Read original diary entry
  (原文)** button opens the full Chinese entry in an in-app reader following the
  Cambridge app’s source-reader pattern, with copy-citation and copy-link
  actions. The original entries are loaded lazily from `journey-sources.js`.
- **Original-text links.** Each original entry has its own shareable state:
  `#journey/<date>/<eventId>/source/<j-src-id>`. The reader dialog exposes
  “Open entry link in new tab” and “Copy link to this original diary entry”.
  The corpus contains no public source URLs (its `permalink` column is an
  internal 10-hex ID), so no external Wenku URL is fabricated or displayed.
- **No Wenku IDs or URLs.** All public IDs are journey-owned: event IDs
  (`j-ev-…`), leg IDs (`j-leg-…`), place IDs (`pl-…`, `wp-…`), chapter IDs
  (`j-ch-…`) and source IDs (`j-src-` + hash of volume/pages/date). Share links,
  data files and the reader use only these.
- **Chinese place labels** are shown only when the label form occurs verbatim in
  the 1946–47 diary (71 of 112 place/waypoint records). Places without an
  attested Chinese form show English only (e.g. Basra, Castel Benito, Crewe,
  Hartford). “Santiniketan 和平村” follows the diary’s own gloss.
- **Confidence and gaps.** Events carry `date_confidence` and `place_confidence`
  (`exact` / `approximate` / `uncertain`), evidence items carry a confidence,
  and `gaps` list unresolved points. `meta.gaps` lists site-wide gaps in the
  itinerary footer.

## Route drawing rules

- **Solid** = dated travel through at least three distinct diary-attested
  waypoints: flight stops, printed rail timetables (Valence/Lyon/Dijon,
  Lausanne/Fribourg/Bern/Zürich/Chur/Filisur, Interlaken/Lauterbrunnen/Wengen/
  Kleine Scheidegg, Reading/Didcot, Newark/New London/Providence, etc.), named
  road via-points, and the daily noon positions logged at sea. Lines are
  great-circle arcs between consecutive attested points; they are schematic
  between points, not literal tracks.
- **Dashed** = dated travel where only the origin and destination are recorded
  (e.g. Hangzhou–Shanghai, New York–Camden, Washington–Pittsburgh, East
  Lansing–Chicago, Chicago–Madison, Champaign–Chicago, Shanghai–Hangzhou and
  several day excursions). Each leg is drawn only between its own attested
  endpoints; gaps are never bridged and no leg is invented.
- Ocean legs are split at the antimeridian in the data so the Pacific track
  wraps correctly.

## Map, controls and accessibility

- **Desktop:** date scrubber and chaptered itinerary on the left; world map
  (MapLibre GL JS with OpenFreeMap Positron, same basemap as the Cambridge
  view) on the right with the evidence card beneath it. Selecting a stop or
  changing the date synchronises scrubber, readable date, itinerary highlight,
  map highlight/view and evidence card. Stops are selectable from the itinerary
  and from map markers (clicking a marker picks the nearest event for that
  place, preferring a documented stay on ties).
- **Narrow screens:** sticky date controls, then the full evidence card, then a
  collapsed map toggle, then the itinerary. The map is not opened or loaded
  until requested and, when opened, scrolls into view below the sticky header.
- **No WebGL / no tiles:** an automatic fallback draws an offline schematic
  world map (vendored Natural Earth land, all legs, accessible stop buttons
  with collision-aware bilingual labels). The “Simple map” button switches
  manually; if MapLibre or WebGL is unavailable the fallback is used
  automatically with a status note.
- **Keyboard:** native range slider (arrows, Home/End; Page Up/Down move one
  week), previous/next day buttons, itinerary buttons with `aria-current`,
  SVG map stops as focusable buttons (Enter/Space), reader dialog with Escape
  close and Tab focus trap. `aria-live` region announces the selected stop.
- **No autoplay:** the page starts on 30 October 1946 with the whole journey
  overview on the map; deep links restore a specific date/stop/original entry.
- **Cambridge/Boston drill-down:** Chapter 6, the evidence card for the nine
  Cambridge/Boston-area events, and the map overlay when zoomed into the
  Boston area link prominently to `index.html` (the existing street-level map).
- **Google Maps:** every selected event with a place point shows an ordinary
  external link (`target="_blank" rel="noopener noreferrer"`) using the
  documented universal URL `https://www.google.com/maps/search/?api=1&query=LAT%2CLON`
  with validated numeric coordinates, labelled **“Open approximate location in
  Google Maps”** with the city/locality precision explanation. At-sea records
  with no single place point do not render the link. Opening it in a new tab
  leaves the journey’s URL/hash state intact.

## URL state (shared-shell friendly)

```
#journey/<YYYY-MM-DD>/<event-id>
#journey/<YYYY-MM-DD>/<event-id>/source/<j-src-id>
```

Invalid fragments announce a notice and restore the canonical hash. The page
falls back gracefully to `#date=…&stop=…` style fragments if ever needed. The
header currently links `journey.html` (Journey, `aria-current="page"`) and
`index.html` (Cambridge & Boston); for a future shared shell these can become
the shell’s two tabs and `#journey/...` routes can be merged with the Cambridge
app’s `#place/...` routes.

## Unresolved dates, legs and uncertainties

- No noon position is recorded for **21 January 1947** in the Atlantic; the solid
  ocean track resumes at the 22 January fix.
- **9 June 1947** was skipped at the International Date Line, so no noon fix
  exists for that date.
- Honolulu, Yokohama, Kobe and Shanghai on the Pacific leg use port-city
  coordinates, not recorded fixes at the moment of landfall.
- **Kobe, 14 June 1947:** the diary records the 2:00–4:30 p.m. port call and
  shipboard observations but does not say Chu went ashore; it is modelled as a
  port call only.
- Nanjing–Kunming arrival is given as 1 p.m. in the entry heading and 2 p.m. in
  the body (flagged in the event).
- The 11 November Basra–Cairo flight is described only as a northward weather
  diversion over Trans-Jordan; the solid line uses Basra and Cairo as waypoints.
- The Tripoli stop is printed “Castelio Benite” and identified as Castel Benito;
  southern Sardinia was an overflight without a landing.
- Day-excursion road/subway/bus paths (Blue Hill, Worcester, Wellesley, Harrow,
  Garston, Watford, Boulder, New York–Camden) are schematic dashed arcs
  between attested endpoints.
- Abbots Moss Cottage is placed at Oakmere village, Cheshire (village-level
  approximation).
- Stay evidence cites arrival/departure anchors and selected dated activities,
  not every uneventful day.

## Local validation performed

- `python3 build_journey.py` → 729 corpus entries loaded, 231/231 days mapped,
  7 chapters, 69 events, 51 legs (29 solid / 22 schematic), 59 selectable stops,
  128 evidence items, 106 original entries bundled.
- `python3 validate_journey.py` → 5,000+ checks pass: corpus match for every
  evidence date/pages/citation/footnote and original text; date-index coverage;
  geometry rules and antimeridian splits; Chinese-label attestation; Google Maps
  URL format/coordinate match; no corpus permalinks/IDs/Wenku URLs in any
  public file; all local references exist and are relative.
- Playwright/Chromium checks (desktop 1440×900 and mobile 390×844):
  - initial world map (MapLibre + Positron tiles), no console/page errors;
  - scrubber, prev/next, Page Up/Down, itinerary Enter, map marker click
    (Boston/Cambridge during the Cambridge stay, Wellesley excursion);
  - evidence card updates, Google Maps link updates per selected stop and opens
    in a new tab with the opener URL unchanged;
  - Cambridge/Boston drill-down card, chapter link, and map overlay link to
    `index.html`;
  - original-text reader opens from an evidence card, shows full Chinese text,
    supports Escape/Tab trapping, deep-links via `#journey/.../source/j-src-…`,
    and copies the entry link/citation;
  - “Simple map” SVG fallback, automatic fallback with blocked OpenFreeMap
    requests, with WebGL disabled, and with the MapLibre script blocked;
  - mobile collapsed map → open (scrolls into view) → simple map → hide;
  - sub-path hosting check under `/chus-cambridge/journey.html` (relative paths
    and lazy assets resolve).

## Update log (mobile flow, source prominence, archival restyle)

### Original Chinese diary passage as primary content
- Selecting any date/stop now shows the diary entry for the **selected day** inline
  near the top of the summary, verbatim and selectable: 23 curated excerpts
  located by start/end anchors in the corpus (e.g. 13 Feb 1947 South Station
  arrival, 19 Nov 1946 Sorbonne opening, 26 Nov 1946 commission meeting) plus an
  opening excerpt (<=150 chars) of the selected day's own entry for every other
  day. Every excerpt records whether earlier/later text was omitted; omission
  markers and a plain-language scope line are shown. Anchor entries are never
  substituted as if written on another day.
- All 231 journey-day diary entries are bundled lazily in `journey-sources.js`;
  inline excerpts live in `journey-data.js` (`day_index`, `day_passages`,
  per-event curated `passages`). Complete entries remain out of the main bundle.
- Each passage shows its diary-entry date, "Selected day" (or "Entry date
  differs from selected day"), Chicago citation directly below, **Read full diary
  entry →** (reader dialog) and **Copy link to entry** (copies the app-owned
  `#journey/<date>/<eventId>/source/<j-src-id>` link without changing the page
  state). The existing evidence card keeps all cited entries and original-text
  reader buttons.

### Dated "People met" and "Activities" facts
- 40 events carry 50 dated fact groups (curated in `journey_content.py`), each
  tied to one diary-entry date and a **Read entry →** link to that day's original
  text. People met are direct encounters only (e.g. 13 Feb 1947: Yuen Ren Chao
  and his wife, Bian Xuepu and Iris Chao at Boston South Station; 19 Nov 1946:
  Yuen Ren Chao, Tongbo and Zhou Lin; 26 Nov 1946: commission attendance and
  speech, no people listed). Facts are grouped by date and never pooled across
  a stay; dates without curated facts show none. Wording is neutral and
  descriptive; no motives or historical interpretation are added.

### Narrow-screen flow (verified at 390×844 and 438×830)
- Sticky date panel now includes flat text jump actions **Map**, **Itinerary**,
  **Evidence (N)** so all three are discoverable alongside the date controls.
- Mobile order: date controls → concise selected-stop summary (heading with
  date/place, primary original passage, short summary, dated facts, Cambridge
  and Google links) → map (collapsed; opens below the sticky panel) → itinerary
  with compact chapter chips (neutral words taken from existing chapter
  headings; full heading as accessible name) → full route/citations/originals
  evidence card.
- Selecting an itinerary item scrolls the new summary directly below the sticky
  panel, moves focus to the stop heading, briefly highlights the summary, and
  offers **Back to itinerary** (returns to the selected item, focused).
  **Itinerary** focuses the current chapter chip at the top of the timeline.
  **Evidence (N)** jumps to and focuses the evidence heading. Reduced-motion
  users get instant scrolling and no pulse animation. Verified that the 8-entry
  at-sea event and Paris stay keep the summary heading visible after selection.

### Material 3 visual system (final direction)
- The Journey view stays inside the existing Cambridge app's Material 3 system:
  same `--md-*` tokens, Roboto UI, 48px top app bar with the existing title
  pattern, filled/outlined/text M3 buttons, secondary/primary-container
  selection states and the same M3 dialog pattern for the reader.
- Hierarchy is simplified within M3: one white selected-stop card + one
  evidence card (16px radius, outline-variant border, no heavy elevation),
  flat divider-separated sections inside, one clear selected state per view
  (primary-container itinerary row, primary route/stop on the map, secondary-
  container nav pill and chapter chip). Decorative chips, pills, redundant
  badges, uppercase eyebrows and most icons were removed; nav, toolbar, facts,
  actions and evidence headings are text-led.
- The original Chinese diary passage remains the most prominent readable text
  (19px desktop / 17px mobile, 1.9 line-height, system CJK serif fallback on an
  M3 surface-container-low inset with a single primary left rule). Everything
  else uses Roboto / M3 typography. One map accent: M3 primary `#39566e` for the
  selected route/stops (base routes secondary `#50606f`).
- Certainty metadata is plain language in the heading block only when it
  changes how to read the record ("Approximate location.", "Date approximate.");
  exact dates/places show no badge. Full confidence data remains in the dataset
  and evidence cards.

### Copy edit
- Removed mechanical labels and repeated instructions: the summary card now
  leads with the stop title, concrete dates/place and the original diary text;
  the "Rail journey / Stay" kicker, confidence badge row, repeated event-vs-
  citation-date paragraph, "Opens in a new tab; this page keeps its date and
  stop" sentence, drill-down instructions and "excerpt selected for this event"
  boilerplate are gone.
- Plain wording: "Day of travel." / "During the stay." / "Arrival day." /
  "Excerpt; later text omitted." / "Complete diary entry." / "City-level pin;
  not an exact address." / "Dashed arc between the recorded endpoints; route
  not recorded." Legend reads "Solid: travel via recorded waypoints" and
  "Dashed: endpoints only, route not recorded". Evidence hint explains diary
  dates once. Reader note is "Original Chinese text as printed."
- Narrative copy uses "Zhu" consistently (title keeps "Coching Chu’s Journey");
  People met lines are short source-verifiable sentences (e.g. "Y. R. Chao
  (元任) and his wife met Zhu at Boston South Station."). Original Chinese
  text and Chicago citations are unchanged.
- Reviewed visible copy at a travel day (13 Feb 1947) and a multi-entry stay
  (Paris, 19 Nov 1946; also 20 Nov and Cambridge 20 Feb 1947).

### Latest validation
- `python3 build_journey.py` → 231 days, 69 events, 51 legs, 59 stops, 128
  evidence items, 231 original entries, 23 curated passages, 50 dated fact
  groups across 40 events.
- `python3 validate_journey.py` → 8,352 checks pass (all evidence/citations/
  originals, day_index/day_passages coverage and verbatim substrings, omission
  flags, fact dates/source IDs/citations, geometry, labels, Google links, no
  Wenku IDs/URLs, relative assets).
- Browser checks (Chromium/Playwright): desktop 1440×900 (realistic diary
  content, Paris stay multi-entry dates 19/20/26 Nov, Cambridge stay day 20 Feb,
  13 Feb travel day facts/passage, original reader, copy entry link, evidence
  jump, schematic fallback, no-WebGL); mobile 390×844 and 438×830 full tap path
  (quick actions, chapter chips, Paris stay, at-sea 8-entry event, evidence
  jump, reader open/close, map open/hide, Back to itinerary, reduced-motion +
  keyboard Enter) with no page errors.


### Arrival-passage fix for multi-place travel days
- `Paris: first UNESCO General Conference` still defaults to its arrival date
  (13 Nov 1946), but now shows the later contiguous arrival passage of that
  entry (Valence → Lyon → Dijon → Paris Gare de Lyon → Hotel George V, 158
  chars): “Excerpt; earlier and later text omitted.” The full 13 Nov entry
  (Marseille breakfast and shopping included) still opens via the reader; the
  selected date is not shifted to 19 Nov.
- The same check was run on every event without a curated excerpt for its start
  date. Arrival-side passages were curated for the Calcutta stay and the
  Kunming→Calcutta flight (4 Nov), Santiniketan excursion (7 Nov), Cheshire
  arrival (24 Dec), London arrival (27 Dec), Cambridge stay arrival (13 Feb),
  Camden (7 May), Washington arrival (8 May), Washington→Pittsburgh departure
  (10 May), Champaign→Chicago arrival and Chicago stay (17 May),
  Chicago→Denver departure (20 May), San Francisco arrival/stay (23 May) and
  the Kobe port call (14 Jun). Curated passages total 41.
- Days without a curated passage show an opening excerpt of that selected day's
  own entry and are labelled “Opening excerpt; later text omitted.”
  (`data-passage="opening"`), distinct from curated excerpts
  (`data-passage="curated"`, “Excerpt; … text omitted.”).

### Wireframe handoff implementation (Material 3 retained)
- **Desktop**: left column has the full date controls and an Itinerary column
  with a plain section select (`Jump to section`, full headings only) and the
  grouped stop list; right column has the map above the reading pane. The
  reading pane leads with the stop heading, dates/place line and the original
  Chinese passage, followed by page-only citation, `Read full entry` / `Copy
  link`, same-day People met & Activities next to their source, collapsed
  `Other dated entries (n) ›`, Cambridge/Google links, and collapsed `Other
  entries and route details (n entries) ›` holding routes, all evidence rows,
  gaps and the copy-citation note. The standalone English summary paragraph was
  removed from the visible reading view.
- **Mobile (≤900 px)**: shared app bar shows short title `Coching Chu` and short
  nav `Journey · Boston` (full labels remain accessible/desktop). A 48 px sticky
  row below the app bar shows `‹ 13 Feb 1947 ›` plus `Map` and `Stops` mode
  buttons. One pane is visible at a time:
  - **Reading (default)**: full date scrubber panel at the top (not sticky;
    scrolls away) + reading card. Same-day facts appear directly under the
    passage; other-dated facts are in `Other dated entries (n) ›`; all cited
    entries/routes are in `Other entries and route details ›`.
  - **Stops**: `Stops` heading + section `<select>` sticky below the compact row,
    grouped stop list. Tapping a stop switches to Reading, scrolls the heading
    below the compact row, moves focus to the heading and briefly highlights the
    card. The selected date is preserved.
  - **Map**: map pane with `Whole journey` / `Simple map`, visible legend below
    the map (`Solid: travel via recorded waypoints`; `Dashed: endpoints only,
    route not recorded`), selected-stop strip (`date · title`) and `Read diary →`.
    Marker selection updates the strip and stays in Map mode; `Read diary →`
    switches to Reading with the same date/stop. Map fallback/no-WebGL works in
    this pane. Tapping the compact date opens Reading at the top and focuses the
    scrubber; prev/next steps dates in any mode.
- **Navigation labels and citations**: visible `Chapter N` labels were removed
  from itinerary headers and jump controls (section headings show the plain
  title, Chinese title and date range; `Jump to section` is the only select
  label). Passages, evidence rows and the reader dialog show printed pagination
  only (`p. 373`, `pp. 238–39`); diary-entry dates remain separate labels. Full
  Chicago citations stay in the data and are copied by the reader’s
  `Copy citation` action (verified) and stored in `data-citation` attributes.
- **Verification**: Playwright/Chromium at 390×844, 438×830 and 1440×900 — pane
  switching with date preservation, sticky compact row (48 px, fits 390 px),
  non-sticky scrubber scroll-away, Stops→Reading focus/scroll for 13 Feb and
  Paris 13 Nov, same-day vs other-dated facts (Paris 19 Nov vs 13 Nov), reader
  open/copy citation, map marker selection → strip → Read diary, no-WebGL mobile
  map fallback, reduced-motion keyboard Enter, desktop map+reading sync and
  Google Maps popup; no page errors. `build_journey.py` / `validate_journey.py`
  pass.

### English-only location labels
- Journey interface labels are English-only: `placeLabel()` returns the English
  place name; map stops, offline SVG labels/tooltips/aria-labels, selected-stop
  strip, stop details, waypoints and place notes no longer show Chinese location
  names. The Chinese chapter subtitles were removed from visible itinerary
  headings (plain English section names + date range remain).
- `name_zh`, `title_zh` and attestation fields remain internal data; the Chinese
  app title (`竺可桢西行记 · 1946–47`), original Chinese diary passages/entries,
  printed-page citations (`p.` / `pp.`) and people’s Chinese names in People met
  were left unchanged.
