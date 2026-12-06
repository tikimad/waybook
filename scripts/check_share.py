#!/usr/bin/env python3
"""Check a static share head and, optionally, anonymous GET responses."""
import argparse
from html.parser import HTMLParser
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

MAX_BYTES = 300000
REQUIRED_META = (
    "description", "og:type", "og:url", "og:title", "og:description",
    "og:image", "og:image:secure_url", "og:image:type", "og:image:width",
    "og:image:height", "og:image:alt", "twitter:card", "twitter:title",
    "twitter:description", "twitter:image", "twitter:image:alt"
)

class Invalid(ValueError):
    pass

class HeadParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_head = False
        self.in_title = False
        self.title_parts = []
        self.metas = {}
        self.meta_counts = {}
        self.canonical = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "head":
            self.in_head = True
        if not self.in_head:
            return
        if tag == "meta":
            key = attrs.get("property") or attrs.get("name")
            if key:
                self.meta_counts[key] = self.meta_counts.get(key, 0) + 1
                self.metas[key] = attrs.get("content", "")
        elif tag == "link" and "canonical" in attrs.get("rel", "").split():
            self.canonical.append(attrs.get("href", ""))
        elif tag == "title":
            self.in_title = True
    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        elif tag == "head":
            self.in_head = False
    def handle_data(self, data):
        if self.in_head and self.in_title:
            self.title_parts.append(data)

def jpeg_dimensions(data):
    if not data.startswith(b"\xff\xd8"):
        raise Invalid("cover is not a JPEG")
    i = 2
    while i < len(data):
        if data[i] != 0xff:
            i += 1
            continue
        while i < len(data) and data[i] == 0xff:
            i += 1
        if i >= len(data):
            break
        marker = data[i]
        i += 1
        if marker in (0xd8, 0xd9) or 0xd0 <= marker <= 0xd7:
            continue
        if i + 2 > len(data):
            break
        length = int.from_bytes(data[i:i+2], "big")
        if length < 2 or i + length > len(data):
            break
        if marker in (0xc0, 0xc1, 0xc2, 0xc3, 0xc5, 0xc6, 0xc7, 0xc9, 0xca, 0xcb, 0xcd, 0xce, 0xcf):
            if length < 7:
                break
            return int.from_bytes(data[i+5:i+7], "big"), int.from_bytes(data[i+3:i+5], "big")
        i += length
    raise Invalid("could not read JPEG dimensions")

def public_image_url(public_url):
    parsed = urlsplit(public_url)
    parent = parsed.path.rsplit("/", 1)[0]
    return f"{parsed.scheme}://{parsed.netloc}{parent}/assets/share-cover.jpg"

def validate_url(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
        raise Invalid("public URL must be an absolute HTTPS URL without credentials")
    if parsed.query or parsed.fragment:
        raise Invalid("public URL must not include a query or fragment")
    if parsed.path and not (parsed.path.endswith("/") or parsed.path.endswith(".html")):
        raise Invalid("public URL path must end in / or .html")

def inspect_head(parser, public_url):
    meta = parser.metas
    for key in REQUIRED_META:
        if parser.meta_counts.get(key) != 1:
            raise Invalid(f"head must contain exactly one {key} meta tag")
        if not meta.get(key, "").strip():
            raise Invalid(f"{key} must not be empty")
    if len(parser.canonical) != 1 or parser.canonical[0] != public_url:
        raise Invalid("exactly one canonical link must equal --public-url")
    title = "".join(parser.title_parts).strip()
    if not title or title != meta["og:title"] or title != meta["twitter:title"]:
        raise Invalid("HTML title, og:title and twitter:title must be non-empty and match")
    if meta["description"] != meta["og:description"] or meta["description"] != meta["twitter:description"]:
        raise Invalid("description, og:description and twitter:description must match")
    image = public_image_url(public_url)
    expected = {
        "og:type": "website", "og:url": public_url, "og:image": image,
        "og:image:secure_url": image, "og:image:type": "image/jpeg",
        "og:image:width": "1080", "og:image:height": "1080",
        "twitter:card": "summary", "twitter:image": image,
        "twitter:image:alt": meta["og:image:alt"]
    }
    for key, value in expected.items():
        if meta[key] != value:
            raise Invalid(f"{key} must equal {value}")
    return image

def get_anonymous(url):
    request = Request(url, headers={"User-Agent": "WaybookShareCheck/1.0"})
    with urlopen(request, timeout=20) as response:
        return response.status, response.headers.get_content_type(), response.read(), response.geturl()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", required=True, type=Path)
    parser.add_argument("--cover", required=True, type=Path)
    parser.add_argument("--public-url", required=True)
    parser.add_argument("--online", action="store_true", help="make anonymous GET requests to final page and image")
    args = parser.parse_args()
    try:
        validate_url(args.public_url)
        cover = args.cover.read_bytes()
        width, height = jpeg_dimensions(cover)
        if (width, height) != (1080, 1080):
            raise Invalid(f"cover is {width}x{height}; expected 1080x1080")
        if len(cover) >= MAX_BYTES:
            raise Invalid(f"cover is {len(cover)} bytes; must be smaller than {MAX_BYTES}")
        head = HeadParser()
        head.feed(args.html.read_text(encoding="utf-8"))
        image_url = inspect_head(head, args.public_url)
        print(f"Static head valid; cover is {width}x{height}, {len(cover)} bytes")
        if args.online:
            for url, content_type in ((args.public_url, "text/html"), (image_url, "image/jpeg")):
                status, actual_type, body, final_url = get_anonymous(url)
                if status != 200 or actual_type != content_type or final_url != url:
                    raise Invalid(f"anonymous GET {url} expected 200 {content_type} without redirect; got {status} {actual_type} {final_url}")
                if url == args.public_url:
                    remote = HeadParser()
                    remote.feed(body.decode("utf-8", errors="replace"))
                    remote_image = inspect_head(remote, args.public_url)
                    if remote_image != image_url:
                        raise Invalid("deployed share image URL differs from local head")
                    for name in REQUIRED_META:
                        if remote.metas.get(name) != head.metas.get(name):
                            raise Invalid(f"deployed {name} differs from local metadata")
                    if "".join(remote.title_parts).strip() != "".join(head.title_parts).strip():
                        raise Invalid("deployed HTML title differs from local title")
                else:
                    actual_dimensions = jpeg_dimensions(body)
                    if actual_dimensions != (1080, 1080) or len(body) >= MAX_BYTES:
                        raise Invalid("deployed JPEG fails dimensions or byte limit")
                    if body != cover:
                        raise Invalid("deployed share JPEG differs from the locally checked cover")
                print(f"Anonymous GET valid: {url} ({actual_type}, {len(body)} bytes)")
    except (OSError, Invalid, HTTPError, URLError) as error:
        print(f"Share check failed: {error}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
