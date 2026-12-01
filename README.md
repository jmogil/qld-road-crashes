# Queensland road crashes: map and statistics <img src="img/hex.png" align="right" height="139" alt="qld-road-crashes hex logo" />

**Live site:** https://jmogil.github.io/qld-road-crashes/

A standalone web app (no server-side code) covering Queensland road crashes from 2001 to 2025. It has six tabs:

- **Map**: crash points (with a ▶ Play animation of crashes accumulating month by month), kernel-density heatmap, Getis-Ord Gi* hotspots (H3 hexes or ABS areas), and SA2/SA3/SA4/LGA/QPS-region choropleths showing counts or rates per 100k. TMR state-controlled roads are an overlay, with an OpenStreetMap basemap. There are quick-zoom buttons (Queensland, South-East Qld, Brisbane, Townsville–Cairns), an on/off switch for the area map, and a Reset all button.
- **Trends**: crash-level time series (counts or rates per 100k with 95% CIs), seasonality, hour × day, crash nature, speed zone, and annual statistics with Poisson AAPC. Uses the same filters as the Map, for Queensland, a police region, an SA4 or an LGA.
- **People**: casualties by age × sex (age–sex-specific rates per 100k), by road user type, and driver-group involvement.
- **Factors**: drink driving, driver speed, fatigue and defective vehicles, by year, severity and region.
- **Vehicles & restraints**: motorcycle, truck and bus involvement; seatbelt and helmet use.
- **About & sources**: data provenance and methods.

Every chart has a CSV download.

## Running it

Data loads through `<script>` tags, so `index.html` works when opened directly. OpenStreetMap's tile servers may refuse requests that have no referrer, which is the case when the file is opened from disk. If the basemap tiles show as blocked, either switch to the "OSM light (CARTO Positron)" basemap or serve the folder:

```
cd qld-road-crashes
python3 -m http.server 8000     # then open http://localhost:8000
```

For GitHub Pages, push the folder contents to a repo and enable Pages. All paths are relative.

You need a current Chrome, Edge, Firefox or Safari (the app uses `DecompressionStream`).

## Files

| Path | What it is |
|---|---|
| `index.html` | The app (HTML, CSS and JS in one file) |
| `data/crashes.js` | 422,482 geocoded crash records, gzipped columnar typed arrays, base64 (~10 MB) |
| `data/areas.js` | ASGS 2021 SA2/SA3/SA4/LGA + derived QPS regions: names, codes, ERP 2001–2025, contiguity |
| `data/topo.js` | TopoJSON boundaries (generalised) + TMR state-controlled roads |
| `data/tables.js` | The five aggregate TMR tables + Queensland ERP by age band and sex |
| `lib/` | Leaflet 1.9.4, topojson-client 3, KDBush 3, h3-js 4.1 (bundled, no CDN) |
| `img/` | Hex logo (SVG and PNG) and browser icons |
| `build-scripts/` | Python used to pull and build the data (see below) |

## Rebuilding the data

1. `pull.py` / `pullreg.py` / `pullagg.py` pull from the data.qld.gov.au CKAN datastore. The direct CSV download returns a bot-check, so these use the API instead.
2. `arc.py` pulls ABS ASGS 2021 boundaries (geo.abs.gov.au) and TMR roads (spatial-gis.information.qld.gov.au).
3. ERP comes from the ABS Data API: `ABS_ANNUAL_ERP_ASGS2021`, `ERP_LGA2025`, `ERP_Q`.
4. `build.py` does the spatial join, contiguity, ERP and crash encoding. mapshaper (`-simplify 8% weighted`, dissolves) builds `topo.js`. `build_tables.py` packs the aggregate tables.

## Data caveats

- The crash file covers January 2001 to December 2025, although the catalogue text says June 2025. Property-damage-only crashes are only included to 2010.
- 598 records have no coordinates and are excluded.
- The five supplementary tables are aggregates (year × QPS region × severity) and are **not linked to crashes**. They map only at QPS-region level.
- QPS regions are approximated from SA2s, assigning each SA2 to the region most often recorded on its crashes. 99.4% of crashes fall in the matching derived region.
- The **Vehicle types table only has January–June 2025** (7,029 casualty crashes against 14,654 in the other tables), so vehicle series stop at 2024.
- Rates are per resident population, not per kilometre travelled.

## Licence and disclaimer

Built by James Ogilvie from publicly available data. Content is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) and code under the [MIT licence](LICENSE).

- Crash data © State of Queensland (Department of Transport and Main Roads), CC BY 4.0, via data.qld.gov.au.
- ASGS boundaries and Estimated Resident Population © Australian Bureau of Statistics, CC BY 4.0.
- State-controlled road network © State of Queensland, CC BY 4.0.
- Basemap © OpenStreetMap contributors (ODbL) and © CARTO.
- Bundled libraries: Leaflet (BSD-2-Clause), topojson-client (ISC), KDBush (ISC), h3-js (Apache-2.0).

Use of these data does not imply endorsement by any data custodian. Any errors are the author's, not the agencies'. This is a research and public-information tool, not an operational one. Please report corrections via [GitHub Issues](https://github.com/jmogil/qld-road-crashes/issues).
