#!/usr/bin/env python3
"""Serve a built static site locally, optionally mounted below a URL path."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
import os

class MountHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, directory, base_path, **kwargs):
        self.base_path = base_path
        super().__init__(*args, directory=str(directory), **kwargs)
    def do_GET(self):
        path = urlsplit(self.path)
        if self.base_path != "/":
            if path.path == "/":
                self.send_response(302); self.send_header("Location", self.base_path); self.end_headers(); return
            if not path.path.startswith(self.base_path):
                self.send_error(404); return
            path = path._replace(path=path.path[len(self.base_path)-1:] or "/")
            self.path = urlunsplit(path)
        super().do_GET()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path); p.add_argument("--host", default="127.0.0.1"); p.add_argument("--port", type=int, default=4173); p.add_argument("--base-path", default="/")
    a = p.parse_args(); base = a.base_path
    if not base.startswith("/") or (base != "/" and not base.endswith("/")) or ".." in base:
        p.error("--base-path must be / or a normalized path ending in /")
    if not a.directory.is_dir(): p.error("directory must exist")
    handler = partial(MountHandler, directory=a.directory.resolve(), base_path=base)
    server = ThreadingHTTPServer((a.host, a.port), handler)
    print(f"Preview: http://{a.host}:{a.port}{base} (Ctrl-C to stop)")
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()

if __name__ == "__main__": main()
