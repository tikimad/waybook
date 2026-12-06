#!/usr/bin/env python3
"""Validate public Waybook JSON and GeoJSON using only the standard library."""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def exact_keys(value, allowed, required, where):
    require(isinstance(value, dict), f"{where}: expected object")
    extras = set(value) - set(allowed)
    missing = set(required) - set(value)
    require(not extras, f"{where}: unknown keys: {', '.join(sorted(extras))}")
    require(not missing, f"{where}: missing keys: {', '.join(sorted(missing))}")


def nonempty(value, where):
    require(isinstance(value, str) and bool(value.strip()), f"{where}: expected non-empty string")


def stable_id(value, where):
    require(
        isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value),
        f"{where}: invalid stable ID",
    )


def iso_date(value, where):
    try:
        dt.date.fromisoformat(value)
    except (TypeError, ValueError):
        raise Invalid(f"{where}: expected ISO date YYYY-MM-DD")


def timezone(value, where):
    try:
        ZoneInfo(value)
    except (TypeError, ZoneInfoNotFoundError):
        raise Invalid(f"{where}: expected an IANA timezone")


def coordinates(value, where):
    require(
        isinstance(value, list) and len(value) == 2,
        f"{where}: coordinates must be [longitude, latitude]",
    )
    longitude, latitude = value
    numeric = all(isinstance(number, (int, float)) and not isinstance(number, bool) for number in value)
    require(numeric, f"{where}: coordinate values must be numbers")
    require(-180 <= longitude <= 180 and -90 <= latitude <= 90, f"{where}: coordinate out of bounds")


def load_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise Invalid(f"{path.name}: {error}")


def validate_geojson(path, kind):
    collection = load_json(path)
    exact_keys(collection, {"type", "features"}, {"type", "features"}, path.name)
    require(collection["type"] == "FeatureCollection", f"{path.name}: expected FeatureCollection")
    require(isinstance(collection["features"], list), f"{path.name}.features: expected array")
    feature_ids = set()

    if kind == "poi":
        allowed_properties = {"id", "name", "category", "destinationId", "dayId", "routeId"}
        accepted_geometry = {"Point"}
    else:
        allowed_properties = {"id", "name", "dayId", "mode"}
        accepted_geometry = {"LineString", "MultiLineString"}

    for index, feature in enumerate(collection["features"]):
        where = f"{path.name}.features[{index}]"
        exact_keys(feature, {"type", "geometry", "properties"}, {"type", "geometry", "properties"}, where)
        require(feature["type"] == "Feature", f"{where}: expected Feature")
        props = feature["properties"]
        exact_keys(props, allowed_properties, {"id", "name"}, f"{where}.properties")
        stable_id(props["id"], f"{where}.properties.id")
        nonempty(props["name"], f"{where}.properties.name")
        require(props["id"] not in feature_ids, f"{path.name}: duplicate feature ID {props['id']}")
        feature_ids.add(props["id"])
        for name, value in props.items():
            if name not in {"id", "name"}:
                nonempty(value, f"{where}.properties.{name}")

        geometry = feature["geometry"]
        exact_keys(geometry, {"type", "coordinates"}, {"type", "coordinates"}, f"{where}.geometry")
        geometry_type = geometry["type"]
        require(geometry_type in accepted_geometry, f"{where}: unsupported geometry type {geometry_type}")
        data = geometry["coordinates"]
        if kind == "poi":
            coordinates(data, where)
            continue
        lines = [data] if geometry_type == "LineString" else data
        require(isinstance(lines, list) and bool(lines), f"{where}: route requires coordinates")
        for line_index, line in enumerate(lines):
            require(isinstance(line, list) and len(line) >= 2, f"{where}: each route line needs at least two points")
            for point_index, point in enumerate(line):
                coordinates(point, f"{where}.coordinates[{line_index}][{point_index}]")
    return collection


def collect_rows(trip, name, allowed, required):
    values = trip[name]
    require(isinstance(values, list), f"{name}: expected array")
    ids = set()
    for index, row in enumerate(values):
        where = f"{name}[{index}]"
        exact_keys(row, allowed, required, where)
        stable_id(row["id"], f"{where}.id")
        require(row["id"] not in ids, f"{name}: duplicate ID {row['id']}")
        ids.add(row["id"])
    return values, ids


def validate(data_dir):
    root = Path(data_dir)
    required_files = {"trip.json", "pois.geojson", "routes.geojson"}
    require(root.is_dir(), f"not a directory: {root}")
    existing = {path.name for path in root.iterdir() if path.is_file()}
    missing = required_files - existing
    require(not missing, f"data directory is missing: {', '.join(sorted(missing))}")

    trip = load_json(root / "trip.json")
    collections = {"meta", "destinations", "days", "stays", "transports"}
    exact_keys(trip, collections, collections, "trip.json")
    meta = trip["meta"]
    meta_fields = {"id", "title", "wordmark", "locale", "dateRange", "timezone", "description", "coverAlt", "theme"}
    exact_keys(meta, meta_fields, meta_fields, "meta")
    stable_id(meta["id"], "meta.id")
    for field in ("title", "wordmark", "locale", "description", "coverAlt"):
        nonempty(meta[field], f"meta.{field}")
    timezone(meta["timezone"], "meta.timezone")

    date_range = meta["dateRange"]
    exact_keys(date_range, {"start", "end"}, {"start", "end"}, "meta.dateRange")
    iso_date(date_range["start"], "meta.dateRange.start")
    iso_date(date_range["end"], "meta.dateRange.end")
    require(date_range["start"] <= date_range["end"], "meta.dateRange.start must not follow end")

    theme = meta["theme"]
    color_names = {"background", "surface", "text", "accent"}
    exact_keys(theme, color_names, color_names, "meta.theme")
    for name, value in theme.items():
        require(isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value), f"meta.theme.{name}: expected #RRGGBB")

    destinations, destination_ids = collect_rows(
        trip, "destinations",
        {"id", "name", "localName", "description", "image", "coordinates"},
        {"id", "name"},
    )
    for destination in destinations:
        nonempty(destination["name"], f"destination {destination['id']}.name")
        if "coordinates" in destination:
            coordinates(destination["coordinates"], f"destination {destination['id']}.coordinates")

    days, day_ids = collect_rows(
        trip, "days",
        {"id", "date", "timezone", "destinationId", "title", "items"},
        {"id", "date", "timezone", "items"},
    )
    activity_ids = set()
    for day in days:
        iso_date(day["date"], f"day {day['id']}.date")
        timezone(day["timezone"], f"day {day['id']}.timezone")
        if day.get("destinationId"):
            require(day["destinationId"] in destination_ids, f"day {day['id']}: unknown destinationId")
        require(isinstance(day["items"], list), f"day {day['id']}.items: expected array")
        for index, item in enumerate(day["items"]):
            where = f"day {day['id']}.items[{index}]"
            allowed = {"id", "title", "localTime", "timezone", "destinationId", "coordinates", "kind", "status", "description", "source"}
            exact_keys(item, allowed, {"id", "title"}, where)
            stable_id(item["id"], f"{where}.id")
            nonempty(item["title"], f"{where}.title")
            require(item["id"] not in activity_ids, f"duplicate activity ID {item['id']}")
            activity_ids.add(item["id"])
            if "localTime" in item:
                valid_time = isinstance(item["localTime"], str) and re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", item["localTime"])
                require(valid_time, f"item {item['id']}.localTime: expected HH:MM")
            if item.get("timezone"):
                timezone(item["timezone"], f"item {item['id']}.timezone")
            if item.get("destinationId"):
                require(item["destinationId"] in destination_ids, f"item {item['id']}: unknown destinationId")
            if "coordinates" in item:
                coordinates(item["coordinates"], f"item {item['id']}.coordinates")

    stays, stay_ids = collect_rows(
        trip, "stays",
        {"id", "destinationId", "name", "checkIn", "checkOut", "description", "image"},
        {"id", "name", "checkIn", "checkOut"},
    )
    for stay in stays:
        nonempty(stay["name"], f"stay {stay['id']}.name")
        iso_date(stay["checkIn"], f"stay {stay['id']}.checkIn")
        iso_date(stay["checkOut"], f"stay {stay['id']}.checkOut")
        require(stay["checkIn"] < stay["checkOut"], f"stay {stay['id']}: checkOut must follow checkIn")
        if stay.get("destinationId"):
            require(stay["destinationId"] in destination_ids, f"stay {stay['id']}: unknown destinationId")

    transports, transport_ids = collect_rows(
        trip, "transports",
        {"id", "from", "to", "departureLocal", "arrivalLocal", "timezone", "departureTimezone", "arrivalTimezone", "status", "source"},
        {"id", "from", "to"},
    )
    for ride in transports:
        nonempty(ride["from"], f"transport {ride['id']}.from")
        nonempty(ride["to"], f"transport {ride['id']}.to")
        for field in ("timezone", "departureTimezone", "arrivalTimezone"):
            if ride.get(field):
                timezone(ride[field], f"transport {ride['id']}.{field}")
        for field in ("departureLocal", "arrivalLocal", "status", "source"):
            if field in ride:
                nonempty(ride[field], f"transport {ride['id']}.{field}")

    all_ids = [meta["id"], *destination_ids, *day_ids, *stay_ids, *transport_ids, *activity_ids]
    require(len(all_ids) == len(set(all_ids)), "IDs must be unique across all trip records")
    pois = validate_geojson(root / "pois.geojson", "poi")
    routes = validate_geojson(root / "routes.geojson", "route")
    for feature in pois["features"]:
        props = feature["properties"]
        if props.get("destinationId"):
            require(props["destinationId"] in destination_ids, f"POI {props['id']}: unknown destinationId")
        if props.get("dayId"):
            require(props["dayId"] in day_ids, f"POI {props['id']}: unknown dayId")
        if props.get("routeId"):
            route_ids = {item["properties"]["id"] for item in routes["features"]}
            require(props["routeId"] in route_ids, f"POI {props['id']}: unknown routeId")
    for feature in routes["features"]:
        day_id = feature["properties"].get("dayId")
        if day_id:
            require(day_id in day_ids, f"route {feature['properties']['id']}: unknown dayId")
    return trip, pois, routes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", required=True, type=Path)
    args = parser.parse_args()
    try:
        trip, pois, routes = validate(args.data_dir)
        print(
            f"Valid public data: {len(trip['destinations'])} destinations, "
            f"{len(trip['days'])} days, {len(pois['features'])} POIs, "
            f"{len(routes['features'])} routes"
        )
    except Invalid as error:
        print(f"Invalid data: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
