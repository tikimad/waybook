#!/usr/bin/env python3
"""Build a clean public static Waybook site from the bundled starter and public data."""
import argparse
import html
import shutil
import sys
import tempfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

from validate_data import Invalid, validate

TOKENS = {
    "__LOCALE__", "__DESCRIPTION__", "__TITLE__", "__PUBLIC_URL__",
    "__OG_IMAGE_URL__", "__COVER_ALT__", "__COLOR_BACKGROUND__"
}

def base_from_url(url):
    parsed = urlsplit(url)
    path = parsed.path
    if path.endswith("/"):
        return path
    if path.endswith("/index.html"):
        return path[:-len("index.html")]
    raise Invalid("--public-url path must end in / or /index.html")

def safe_public_url(url):
    p = urlsplit(url)
    if p.scheme != "https" or not p.netloc or p.username or p.password or p.query or p.fragment:
        raise Invalid("--public-url must be absolute HTTPS, without credentials, query or fragment")
    return url.rstrip("/") + "/" if p.path == "" else url

def is_image_file(path):
    data = path.read_bytes()[:32]
    suffix = path.suffix.lower()
    signatures = {
        ".jpg": data.startswith(b"\xff\xd8"),
        ".jpeg": data.startswith(b"\xff\xd8"),
        ".png": data.startswith(b"\x89PNG\r\n\x1a\n"),
        ".webp": data.startswith(b"RIFF") and data[8:12] == b"WEBP",
        ".avif": data[4:12] in (b"ftypavif", b"ftypavis"),
    }
    return signatures.get(suffix, False)

def image_references(trip):
    result = set()
    for row in trip["destinations"] + trip["stays"]:
        name = row.get("image")
        if name:
            path = PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts or "\\" in name or path.as_posix() != name or not name.startswith("assets/"):
                raise Invalid(f"image path must stay under assets/: {name}")
            if path.as_posix() in {"assets/app.js", "assets/styles.css", "assets/share-cover.jpg"}:
                raise Invalid(f"image path conflicts with generated site asset: {name}")
            result.add(path.as_posix())
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="Starter site directory")
    parser.add_argument("--data-dir", required=True, type=Path, help="Directory containing the three public files")
    parser.add_argument("--cover", required=True, type=Path, help="Dedicated 1080x1080 JPEG under 300000 bytes")
    parser.add_argument("--public-url", required=True, help="Final absolute HTTPS page URL")
    parser.add_argument("--out", required=True, type=Path, help="New output directory; must not exist")
    parser.add_argument("--base-path", help="Expected deployment path, for example / or /trips/summer/")
    args = parser.parse_args()
    try:
        public_url = safe_public_url(args.public_url)
        base_path = base_from_url(public_url)
        if args.base_path is not None and args.base_path != base_path:
            raise Invalid(f"--base-path must match the URL path: {base_path}")
        trip, _, _ = validate(args.data_dir)
        references = image_references(trip)
        starter = args.source
        required = [starter / "index.html", starter / "assets" / "app.js", starter / "assets" / "styles.css"]
        for file in required:
            if not file.is_file():
                raise Invalid(f"starter file missing: {file}")
        from check_share import jpeg_dimensions, MAX_BYTES, public_image_url
        cover_bytes = args.cover.read_bytes()
        width, height = jpeg_dimensions(cover_bytes)
        if (width, height) != (1080, 1080) or len(cover_bytes) >= MAX_BYTES:
            raise Invalid("cover must be a 1080x1080 JPEG smaller than 300000 bytes")
        for ref in references:
            source_image = starter / ref
            assets_root = (starter / "assets").resolve()
            resolved = source_image.resolve()
            if not resolved.is_relative_to(assets_root) or not source_image.is_file() or source_image.is_symlink():
                raise Invalid(f"local image missing or unsafe: {ref}")
            if not is_image_file(source_image):
                raise Invalid(f"unsupported or invalid local image: {ref}")
        out = args.out.resolve()
        if out.exists():
            raise Invalid(f"output already exists; choose a new directory: {out}")
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="waybook-build-", dir=out.parent) as temp:
            stage = Path(temp) / "site"
            (stage / "assets").mkdir(parents=True)
            (stage / "data").mkdir()
            description = html.escape(trip["meta"]["description"], quote=True)
            replacements = {
                "__LOCALE__": html.escape(trip["meta"]["locale"], quote=True),
                "__DESCRIPTION__": description,
                "__TITLE__": html.escape(trip["meta"]["title"], quote=True),
                "__PUBLIC_URL__": html.escape(public_url, quote=True),
                "__OG_IMAGE_URL__": html.escape(public_image_url(public_url), quote=True),
                "__COVER_ALT__": html.escape(trip["meta"]["coverAlt"], quote=True),
                "__COLOR_BACKGROUND__": html.escape(trip["meta"]["theme"]["background"], quote=True)
            }
            page = (starter / "index.html").read_text(encoding="utf-8")
            for token, value in replacements.items():
                page = page.replace(token, value)
            if any(token in page for token in TOKENS):
                raise Invalid("unexpanded HTML template token")
            (stage / "index.html").write_text(page, encoding="utf-8")
            for filename in ("app.js", "styles.css"):
                shutil.copyfile(starter / "assets" / filename, stage / "assets" / filename)
            shutil.copyfile(args.cover, stage / "assets" / "share-cover.jpg")
            for ref in references:
                target = stage / ref
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(starter / ref, target)
            for filename in ("trip.json", "pois.geojson", "routes.geojson"):
                shutil.copyfile(args.data_dir / filename, stage / "data" / filename)
            stage.rename(out)
        print(f"Built public Waybook at {out}")
        print(f"Canonical URL: {public_url}; deployment base path: {base_path}")
    except (OSError, Invalid) as error:
        print(f"Build failed: {error}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__": raise SystemExit(main())
