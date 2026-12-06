# Waybook data and privacy contract

`trip.json` is public, deployable content. It must contain only facts intentionally visible to anyone with the URL. Use the strict schema in `schemas/public-trip.schema.json` and validate cross-references with `scripts/validate_data.py`.

## Public input directory

Provide three standalone files in `--data-dir`:

- `trip.json`: metadata, destinations, days, stays, transports.
- `pois.geojson`: a GeoJSON FeatureCollection of Point features; it may be empty.
- `routes.geojson`: a GeoJSON FeatureCollection of LineString or MultiLineString features; it may be empty.

Stable IDs are unique strings. Dates are ISO `YYYY-MM-DD`; local times use `HH:MM` and inherit the containing day's IANA timezone unless an item overrides it. Coordinates are `[longitude, latitude]`. The `trip.json` transport record can use one `timezone` or distinct `departureTimezone` and `arrivalTimezone` fields. Day items may reference destination IDs; missing routes or POIs should not prevent the rest of the site from rendering. The validator checks references and coordinate bounds.

`meta.dateRange` has inclusive `start` and `end` dates. `meta.theme` has exactly four semantic hex colors: `background`, `surface`, `text`, `accent`. `meta.wordmark` is the short site identity; `meta.coverAlt` describes the dedicated share cover. `meta.description` is a concise trip-specific description for the page and social cards. The builder receives the cover separately and publishes it as `assets/share-cover.jpg`.

## Personal-only data

Do not add personal fields to the public trip file. The starter keeps checklist state, personal notes, and edits in localStorage under a versioned key. Export creates a JSON backup matching `schemas/personal-backup.schema.json`; import validates and previews the replacement scope before the user confirms. Keep personal backup in the browser/download path, never copied by the static builder. If a user requests cloud sync, treat it as a separate authenticated backend design and authorization.

## Source and uncertainty

Keep useful provenance and status attached to the relevant public item only when it helps a reader understand whether a time or plan is confirmed. Avoid turning private booking artifacts, identifiers, costs, or contact details into public data by default. Do not silently convert estimates into facts.
