# Waybook layout guidance

Treat the trip as the content structure. The default site has a public editorial reading view and a personal view at `?mode=personal`; keep operational tools in the personal view. Show only public sections supported by trip data. Keep special contingencies concise and tied to specific facts: record the trigger, decision cutoff, affected stable IDs, primary and alternate plan, and personal-only operational notes. Do not add a generic contingency editor.

## Visual system

- Choose semantic theme tokens from the user's requested mood or brand: background, surface, text, accent. Keep contrast legible and do not inherit another trip's palette.
- Use serif display typography with sans-serif body text and sensible local/system fallbacks. Avoid requiring a remote font service.
- Use fine 1px hairlines and whitespace for ordinary separation. Keep photo edges square or nearly square (0–2px), controls modestly rounded (4–6px), and reserve larger rounding for dialogs or overlays.
- Align times in a stable column with tabular numerals. Make the reading order clear: title, date range, destination, day and activity.
- Keep captions with their images; use alt text that describes the visible subject. A dedicated cover may also serve as the hero image, while destination imagery uses local, user-supplied files.
- Use visible keyboard focus and comfortably sized controls. Reserve shadows for overlays that need separation.

## Pass 2 visual audit

Remove decorative eyebrow labels repeated on each card, CTA arrow characters (`→`), and dense `A · B · C` separators. Replace them with plain labels, clear verbs, key/value layout, or whitespace. Keep page content direct and high-signal.

## Responsive review

Review at 320px, 390px and 1440px. Check cover crop and title, long place names, dates, nav, itinerary time alignment, image captions, touch targets, and map controls. Keep navigation usable without horizontal page overflow. Honor reduced-motion preferences.

## Maps and routes

The starter draws provided POIs and routes in an inline SVG without a map provider. It works without map tiles and avoids sending locations to a third party. Keep a POI link to its related day or destination when its stable ID reference is available. GeoJSON may contain empty FeatureCollections. A third-party map is an explicit optional enhancement when the user requests it and accepts the network/data tradeoff.
