---
name: waybook
description: Build or edit a complete, shareable travel waybook website from trip materials, with public and personal views. Use for a route-book website, not itinerary-only advice, booking checks, travel documents, or a general tourism landing page.
metadata:
  short-description: Build a travel waybook website
---

# Waybook

Use this skill when the user wants a digital travel guide, personal trip journal, or shareable itinerary website. Treat supplied trip facts and the user's latest decisions as the source of truth; preserve unknowns as unknowns and keep the site focused on the requested trip.

## Workflow

1. Inspect the project, trip handoff and assets. Separate confirmed facts, estimates, open questions, and user preferences. Resolve conflicts using the latest user-approved source. Do not put copied handoff instructions into a future trip's default prompts. Keep the site about the trip itself, not standalone advice, booking checks, document storage, or a tourism campaign.
2. Choose the page structure and visual direction from the actual content; routine design direction does not need a separate approval step. Prefer a clear editorial reading flow, responsive typography and imagery, restrained decoration, and consistent semantic design tokens. Use data-driven destinations, day plans and related records rather than duplicating facts across views. Omit empty public sections.
3. For a new Waybook, build both a public editorial view and a `?mode=personal` view by default. For an existing site, respect the requested scope and established mode behavior. Keep practical tools and private edits in personal UI; keep the public reading view clean. Keep public facts and personal state separate. Only the allowlisted `trip.json`, `pois.geojson` and `routes.geojson` files enter a build. Personal notes and checklist state stay in localStorage or a private service explicitly requested by the user. Never treat hidden controls or query parameters as access control.
4. Build a static site with a functioning local preview. Include both views by default, and add operational tools beyond basic local notes, checklist and backup only when the user requests them. Local personal edits use localStorage and a JSON backup with schema/version checks and a preview before replacement. A whole-site Service Worker is optional; do not add cache behavior or claim offline support by default.
5. Prepare the page title, description, canonical URL, OG title, OG description and OG image in the static `<head>`. Require an absolute HTTPS canonical public URL and a dedicated 1080×1080 JPEG smaller than 300000 bytes. Check the actual published URL and image with anonymous GET when online checks are authorized and available. Static metadata checks do not establish that a WeChat card renders correctly; treat a real WeChat share-card check as a separate platform acceptance step. Read [social sharing](references/social-sharing.md) when needed.
6. Validate data and references with the packaged scripts. Use [data schema](references/data-schema.md) and [layout guidance](references/layout.md) as needed. Do not run a build or write generated files outside the user's authorized workspace.

## Design and content rules

- **禁止过度防御**：不要在代码或文案中堆砌冗余的兜底逻辑、免责声明或无意义的边界假设（例如反复强调“请以官网最新信息为准”、“如遇天气变化请自行调整”等）。
- **禁止过度提示**：不要在路书页面中塞入大量“温馨提示”、“注意事项”、“贴心小贴士”等干扰阅读的碎碎念，保持信息克制、直接、高信噪比。
- **禁止过度关注细枝末节**：聚焦核心行程动线、关键时间节点和视觉呈现，不要在无关紧要的边缘细节上过度展开或反复校验。
- **严防业务数据污染**：交接材料中的具体核对项属于该次行程，严禁将其泛化为未来路书的默认提示或模板内容。
- Handoff-specific checks belong to that trip. Do not generalize them into default reminders or template content for future waybooks.
- Do not carry over a prior project's brand, palette, fonts, location data, photos, route, lodging, or private records unless the user explicitly asks.
- Use real imagery only when the user provides it or its source and reuse rights are clear. Keep image alt text factual.

## Packaged helpers

- `scripts/validate_data.py --data-dir DIR`: validate public JSON and GeoJSON inputs.
- `scripts/check_share.py --html FILE --cover JPEG --public-url URL [--online]`: check the static head and, only with `--online`, anonymous public responses.
- `scripts/build_site.py --source DIR --data-dir DIR --cover JPEG --public-url URL --out DIR [--base-path PATH]`: create a clean static output from the starter and public-only data.
- `scripts/preview_site.py DIR [--host HOST] [--port PORT] [--base-path PATH]`: serve a local preview.

Personal backup format and strict public data allowlist are defined in [data schema](references/data-schema.md) and `references/schemas/`.
