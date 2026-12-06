const $ = (selector) => document.querySelector(selector);
const readJson = async (path) => {
  const response = await fetch(new URL(path, import.meta.url));
  if (!response.ok) throw new Error(`Could not load ${path}`);
  return response.json();
};
const [trip, pois, routes] = await Promise.all([
  readJson("../data/trip.json"),
  readJson("../data/pois.geojson"),
  readJson("../data/routes.geojson")
]);
const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;"
}[c]));
const personalMode = new URLSearchParams(location.search).get("mode") === "personal";
const storageKey = `waybook.personal.v1.${trip.meta.id}`;
const activityIds = new Set(trip.days.flatMap((day) => day.items.map((item) => item.id)));
const emptyPersonalState = () => ({ checklist: {}, notes: {}, overrides: {} });
let personal = personalMode ? readPersonal() : {};

function readPersonal() {
  try {
    const raw = localStorage.getItem(storageKey);
    if (!raw) return emptyPersonalState();
    const saved = JSON.parse(raw);
    if (!saved || saved.schemaVersion !== 1 || !saved.items || typeof saved.items !== "object" || Array.isArray(saved.items)) {
      return emptyPersonalState();
    }
    const normalized = { ...saved.items };
    for (const field of ["checklist", "notes", "overrides"]) {
      if (!Object.hasOwn(normalized, field)) normalized[field] = {};
    }
    return validItems(normalized) ? normalized : emptyPersonalState();
  } catch {
    return emptyPersonalState();
  }
}

function savePersonal() {
  if (!personalMode) return;
  localStorage.setItem(storageKey, JSON.stringify({ schemaVersion: 1, items: personal }));
}

function localAsset(path) {
  if (!path) return "";
  const pieces = path.split("/");
  if (!path.startsWith("assets/") || pieces.some((part) => !part || part === "." || part === "..") || path.includes("\\")) return "";
  return pieces.map(encodeURIComponent).join("/");
}

function render() {
  document.documentElement.lang = trip.meta.locale;
  for (const [token, value] of Object.entries(trip.meta.theme)) {
    const cssName = { background: "--page", surface: "--surface", text: "--text", accent: "--accent" }[token];
    document.documentElement.style.setProperty(cssName, value);
  }
  $("#wordmark").textContent = trip.meta.wordmark;
  $("#trip-title").textContent = trip.meta.title;
  $("#date-range").textContent = trip.meta.dateRange.start === trip.meta.dateRange.end ? trip.meta.dateRange.start : `${trip.meta.dateRange.start} — ${trip.meta.dateRange.end}`;
  $("#trip-description").textContent = trip.meta.description;
  $("#footer-title").textContent = trip.meta.wordmark;

  const destinations = $("#destinations");
  destinations.hidden = trip.destinations.length === 0;
  $("[data-nav=destinations]").hidden = destinations.hidden;
  $("#destination-list").innerHTML = trip.destinations.map((destination) => {
    const image = localAsset(destination.image);
    return `<article class="destination" id="destination-${escapeHtml(destination.id)}">${image ? `<img src="${escapeHtml(image)}" alt="${escapeHtml(destination.name)}">` : ""}<h3>${escapeHtml(destination.name)}</h3>${destination.localName ? `<p>${escapeHtml(destination.localName)}</p>` : ""}${destination.description ? `<p>${escapeHtml(destination.description)}</p>` : ""}</article>`;
  }).join("");

  const days = $("#days");
  days.hidden = trip.days.length === 0;
  $("[data-nav=days]").hidden = days.hidden;
  $("#day-list").innerHTML = trip.days.map((day) => {
    const destination = trip.destinations.find((entry) => entry.id === day.destinationId);
    return `<article class="day" id="day-${escapeHtml(day.id)}"><div class="day-date"><strong>${escapeHtml(day.date)}</strong>${destination ? `<br><a href="#destination-${escapeHtml(destination.id)}">${escapeHtml(destination.name)}</a>` : ""}</div><div><h3>${escapeHtml(day.title || day.date)}</h3>${day.items.map((item) => `<div class="item" id="item-${escapeHtml(item.id)}"><time>${escapeHtml(item.localTime || "")}</time><div><strong>${escapeHtml(item.title)}</strong>${item.status ? `<span class="status">${escapeHtml(item.status)}</span>` : ""}${item.description ? `<p>${escapeHtml(item.description)}</p>` : ""}</div></div>`).join("")}</div></article>`;
  }).join("");

  const stays = $("#stays");
  stays.hidden = trip.stays.length === 0;
  $("[data-nav=stays]").hidden = stays.hidden;
  $("#stay-list").innerHTML = trip.stays.map((stay) => {
    const image = localAsset(stay.image);
    return `<article class="stay">${image ? `<img src="${escapeHtml(image)}" alt="${escapeHtml(stay.name)}">` : ""}<p class="date-range">${escapeHtml(stay.checkIn)} — ${escapeHtml(stay.checkOut)}</p><h3>${escapeHtml(stay.name)}</h3>${stay.description ? `<p>${escapeHtml(stay.description)}</p>` : ""}</article>`;
  }).join("");

  const transports = $("#transports");
  transports.hidden = trip.transports.length === 0;
  $("[data-nav=transports]").hidden = transports.hidden;
  $("#transport-list").innerHTML = trip.transports.map((ride) => {
    const departureZone = ride.departureTimezone || ride.timezone || "";
    const arrivalZone = ride.arrivalTimezone || ride.timezone || "";
    return `<article class="day"><div class="day-date">${escapeHtml(ride.status || "Transport")}</div><div><h3>${escapeHtml(ride.from)} to ${escapeHtml(ride.to)}</h3><p>${ride.departureLocal ? `${escapeHtml(ride.departureLocal)}${departureZone ? ` · ${escapeHtml(departureZone)}` : ""}` : ""}${ride.arrivalLocal ? ` — ${escapeHtml(ride.arrivalLocal)}${arrivalZone ? ` · ${escapeHtml(arrivalZone)}` : ""}` : ""}</p></div></article>`;
  }).join("");

  const mapSection = $("#map-section");
  const mapFeatures = [...pois.features, ...routes.features];
  mapSection.hidden = mapFeatures.length === 0;
  $("[data-nav=map]").hidden = mapSection.hidden;
  renderMap();
  renderRouteSketch();
  renderPersonal();
  $("#personal-toggle").setAttribute("aria-pressed", String(personalMode));
  $("#personal-toggle").textContent = personalMode ? "Public view" : "Personal mode";
  $("#personal-toggle").onclick = () => {
    const url = new URL(location.href);
    if (personalMode) url.searchParams.delete("mode");
    else url.searchParams.set("mode", "personal");
    location.href = url.href;
  };
}

function renderMap() {
  const pointFeatures = pois.features.filter((feature) => feature.geometry?.type === "Point");
  const lineFeatures = routes.features.filter((feature) => ["LineString", "MultiLineString"].includes(feature.geometry?.type));
  const coords = [];
  pointFeatures.forEach((feature) => coords.push(feature.geometry.coordinates));
  lineFeatures.forEach((feature) => {
    const geometry = feature.geometry;
    const lines = geometry.type === "LineString" ? [geometry.coordinates] : geometry.coordinates;
    lines.forEach((line) => coords.push(...line));
  });
  const host = $("#map-content");
  if (!coords.length) { host.replaceChildren(); return; }
  const xs = coords.map((point) => point[0]);
  const ys = coords.map((point) => point[1]);
  const minX = Math.min(...xs), maxX = Math.max(...xs), minY = Math.min(...ys), maxY = Math.max(...ys);
  const project = ([x, y]) => [20 + (x - minX) / (maxX - minX || 1) * 560, 20 + (maxY - y) / (maxY - minY || 1) * 320];
  const featureLines = lineFeatures.map((feature) => {
    const geometry = feature.geometry;
    const lines = geometry.type === "LineString" ? [geometry.coordinates] : geometry.coordinates;
    return `<g id="route-${escapeHtml(feature.properties.id)}">${lines.map((line) => `<polyline points="${line.map((point) => project(point).join(",")).join(" ")}"/>`).join("")}</g>`;
  }).join("");
  const featurePoints = pointFeatures.map((feature) => {
    const [x, y] = project(feature.geometry.coordinates);
    const name = feature.properties.name;
    return `<g><circle cx="${x}" cy="${y}" r="5"/><text x="${x + 9}" y="${y - 7}">${escapeHtml(name)}</text></g>`;
  }).join("");
  const links = [
    ...pointFeatures.map((feature) => ({ ...feature.properties, kind: "Place" })),
    ...lineFeatures.map((feature) => ({ ...feature.properties, kind: "Route" }))
  ].map((props) => {
    const day = trip.days.find((entry) => entry.id === props.dayId);
    const destination = trip.destinations.find((entry) => entry.id === props.destinationId);
    const href = day ? `#day-${encodeURIComponent(day.id)}` : destination ? `#destination-${encodeURIComponent(destination.id)}` : "";
    const name = href ? `<a href="${href}">${escapeHtml(props.name)}</a>` : escapeHtml(props.name);
    const route = props.routeId ? ` <a href="#route-${encodeURIComponent(props.routeId)}">Route</a>` : "";
    return `<li>${name}${route} <span>${escapeHtml(props.kind)}${props.category ? ` — ${escapeHtml(props.category)}` : ""}</span></li>`;
  }).join("");
  host.innerHTML = `<svg class="map-svg" viewBox="0 0 600 360" role="img" aria-label="Trip route map"><g fill="none" stroke="currentColor" stroke-width="2">${featureLines}</g><g fill="var(--accent)" stroke="var(--surface)" stroke-width="2">${featurePoints}</g></svg><ul class="poi-list">${links}</ul>`;
}

function renderRouteSketch() {
  const points = trip.destinations.filter((destination) => destination.coordinates).map((destination) => ({ name: destination.name, coordinates: destination.coordinates }));
  for (const feature of pois.features) {
    if (feature.geometry?.type === "Point") points.push({ name: feature.properties.name, coordinates: feature.geometry.coordinates });
  }
  for (const feature of routes.features) {
    const geometry = feature.geometry;
    const lines = geometry?.type === "LineString" ? [geometry.coordinates] : geometry?.type === "MultiLineString" ? geometry.coordinates : [];
    for (const line of lines) points.push(...line.map((coordinates, index) => ({ name: index === 0 || index === line.length - 1 ? feature.properties.name : "", coordinates })));
  }
  const host = $("#route-sketch");
  if (points.length < 2) { host.hidden = true; host.replaceChildren(); return; }
  host.hidden = false;
  const xValues = points.map((point) => point.coordinates[0]);
  const yValues = points.map((point) => point.coordinates[1]);
  const minX = Math.min(...xValues), maxX = Math.max(...xValues), minY = Math.min(...yValues), maxY = Math.max(...yValues);
  const project = ([x, y]) => [20 + (x - minX) / (maxX - minX || 1) * 360, 20 + (maxY - y) / (maxY - minY || 1) * 160];
  const plotted = points.map((point) => project(point.coordinates));
  host.innerHTML = `<svg viewBox="0 0 400 200" role="img" aria-label="Route overview"><polyline points="${plotted.map((point) => point.join(",")).join(" ")}" fill="none" stroke="currentColor" stroke-width="1.5" stroke-dasharray="3 5"/>${plotted.map((point, index) => `<circle cx="${point[0]}" cy="${point[1]}" r="4" fill="currentColor"/>${points[index].name ? `<text x="${point[0] + 7}" y="${point[1] - 6}" font-size="10">${escapeHtml(points[index].name)}</text>` : ""}`).join("")}</svg>`;
}

function renderPersonal() {
  $("#personal").hidden = !personalMode;
  if (!personalMode) return;
  const rows = trip.days.flatMap((day) => day.items.map((item) => ({ id: item.id, title: item.title })));
  $("#personal-items").innerHTML = rows.map((item) => `<label class="personal-row"><input type="checkbox" data-check="${escapeHtml(item.id)}" ${personal.checklist?.[item.id] ? "checked" : ""}><span>${escapeHtml(item.title)}</span><input type="text" data-note="${escapeHtml(item.id)}" value="${escapeHtml(personal.notes?.[item.id] || "")}" aria-label="Personal note for ${escapeHtml(item.title)}" placeholder="Personal note"></label>`).join("");
  $("#personal-items").querySelectorAll("[data-check]").forEach((input) => input.addEventListener("change", () => {
    personal.checklist ||= {}; personal.checklist[input.dataset.check] = input.checked; savePersonal();
  }));
  $("#personal-items").querySelectorAll("[data-note]").forEach((input) => input.addEventListener("change", () => {
    personal.notes ||= {}; if (input.value) personal.notes[input.dataset.note] = input.value; else delete personal.notes[input.dataset.note]; savePersonal();
  }));
}

function validItems(items) {
  if (!items || typeof items !== "object" || Array.isArray(items)) return false;
  if (Object.keys(items).some((key) => !["checklist", "notes", "overrides"].includes(key))) return false;
  if (!["checklist", "notes", "overrides"].every((key) => items[key] && typeof items[key] === "object" && !Array.isArray(items[key]))) return false;
  if (Object.entries(items.checklist).some(([id, value]) => !activityIds.has(id) || typeof value !== "boolean")) return false;
  if (Object.entries(items.notes).some(([id, value]) => !activityIds.has(id) || typeof value !== "string")) return false;
  return Object.entries(items.overrides).every(([id, values]) => activityIds.has(id) && values && typeof values === "object" && !Array.isArray(values) && Object.keys(values).every((key) => ["title", "localTime", "status", "description"].includes(key)) && Object.values(values).every((value) => typeof value === "string" || value === null));
}

function validBackup(data) {
  return Boolean(data && data.schemaVersion === 1 && typeof data.updatedAt === "string" && Number.isFinite(Date.parse(data.updatedAt)) && validItems(data.items));
}

$("#backup-export").onclick = () => {
  const backup = { schemaVersion: 1, updatedAt: new Date().toISOString(), items: { checklist: personal.checklist || {}, notes: personal.notes || {}, overrides: personal.overrides || {} } };
  const blob = new Blob([JSON.stringify(backup, null, 2)], { type: "application/json" });
  const link = document.createElement("a"); link.href = URL.createObjectURL(blob); link.download = "waybook-personal-backup.json"; link.click(); URL.revokeObjectURL(link.href);
};
let candidate = null;
$("#backup-file").addEventListener("change", async (event) => {
  candidate = null; $("#backup-import").disabled = true;
  const file = event.target.files[0]; if (!file) return;
  try {
    const parsed = JSON.parse(await file.text());
    if (!validBackup(parsed)) throw new Error("schema");
    candidate = parsed; $("#backup-import").disabled = false;
    const total = Object.keys(parsed.items.checklist).length + Object.keys(parsed.items.notes).length + Object.keys(parsed.items.overrides).length;
    $("#restore-preview").textContent = `Preview: replace local checklist, notes and overrides (${total} saved fields).`;
  } catch { $("#restore-preview").textContent = "Backup JSON or schema is invalid."; }
});
$("#backup-import").onclick = () => {
  if (!candidate || !validBackup(candidate)) return;
  if (!window.confirm($("#restore-preview").textContent + " Continue?")) return;
  personal = structuredClone(candidate.items); savePersonal(); $("#restore-preview").textContent = "Personal backup restored."; renderPersonal();
};
render();
