#!/usr/bin/env python3
"""Tiny static server for the built game (Tailscale / LAN friendly).

Compared with ``python3 -m http.server`` this adds:

* correct MIME types for the self-hosted Pyxel / Pyodide runtime
  (``.wasm`` → application/wasm, ``.mjs`` → text/javascript, ...),
* long cache headers for the versioned runtime and icons so the ~18 MB runtime
  is only downloaded once per device, and ``no-cache`` for index.html / sw.js,
* a threaded server, so the browser can fetch the runtime files in parallel.

Usage:
    python3 scripts/serve.py --port 8094 --directory dist
"""

import argparse
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

EXTRA_TYPES = {
    ".wasm": "application/wasm",
    ".mjs": "text/javascript",
    ".js": "text/javascript",
    ".json": "application/json",
    ".whl": "application/octet-stream",
    ".zip": "application/zip",
    ".ico": "image/vnd.microsoft.icon",
    ".webmanifest": "application/manifest+json",
}

IMMUTABLE_PREFIXES = ("/runtime/", "/icon-", "/apple-touch-icon", "/favicon-")


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                      **EXTRA_TYPES, "": "application/octet-stream"}

    def end_headers(self):
        path = self.path.split("?", 1)[0].split("#", 1)[0]
        name = path.rsplit("/", 1)[-1]
        if path.startswith(IMMUTABLE_PREFIXES):
            self.send_header("Cache-Control", "public, max-age=604800")
        elif name in ("index.html", "") or name == "sw.js" or name == "manifest.json" or path == "/":
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, fmt, *args):
        # keep the journal quiet except for real errors
        if args and str(args[1])[:1] in ("4", "5"):
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8094)
    ap.add_argument("--bind", default="0.0.0.0")
    ap.add_argument("--directory", default=os.path.join(root, "dist"))
    args = ap.parse_args()
    directory = os.path.abspath(args.directory)
    if not os.path.isdir(directory):
        sys.exit("error: directory not found: %s (run scripts/build_web.sh first)" % directory)

    from functools import partial
    handler = partial(Handler, directory=directory)
    ThreadingHTTPServer.allow_reuse_address = True
    httpd = ThreadingHTTPServer((args.bind, args.port), handler)
    print("Serving %s on http://%s:%d/ (Ctrl+C to stop)" % (directory, args.bind, args.port), flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
