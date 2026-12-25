"""Stdlib-only web server for FET Bias & Q-Point Analyzer (Lab 06).

Run:  python app.py [--port 8000] [--host 127.0.0.1]
The API recomputes every result from the current request body; nothing is cached.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from fet_analyzer import InputError, analyze, presets_payload

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"


class Handler(BaseHTTPRequestHandler):
    server_version = "FETAnalyzer/1.0"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send(self, status, body: bytes, ctype: str):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8")

    def _serve_file(self, path: Path):
        try:
            resolved = path.resolve()
            if not str(resolved).startswith(str(STATIC.resolve())):
                raise FileNotFoundError
            data = resolved.read_bytes()
        except (FileNotFoundError, IsADirectoryError):
            self._json({"error": "not found"}, 404)
            return
        ctype = mimetypes.guess_type(str(resolved))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        self._send(200, data, ctype)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/presets":
            self._json(presets_payload())
        elif path == "/api/health":
            self._json({"ok": True, "service": "fet-bias-analyzer", "lab": "06"})
        elif path in ("/", "/index.html"):
            self._serve_file(STATIC / "index.html")
        elif path.startswith("/static/"):
            self._serve_file(STATIC / path[len("/static/"):])
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        if urlparse(self.path).path != "/api/analyze":
            self._json({"error": "not found"}, 404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > 1_000_000:
            self._json({"status": "INPUT_INVALID", "error": "invalid request size"}, 400)
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._json({"status": "INPUT_INVALID", "error": "invalid JSON body"}, 400)
            return
        try:
            result = analyze(payload)
        except InputError as exc:
            self._json({"status": "INPUT_INVALID", "error": str(exc),
                        "errors": exc.messages}, 400)
            return
        except Exception as exc:  # defensive: never return a stale/pretend result
            self._json({"status": "INPUT_INVALID", "error": f"calculation error: {exc}"}, 400)
            return
        self._json(result, 200)


def run(host="127.0.0.1", port=8000):
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"FET Bias & Q-Point Analyzer (Lab 06) running at http://{host}:{port}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Lab 06 FET Bias & Q-Point Analyzer web app")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args(argv)
    run(args.host, args.port)


if __name__ == "__main__":
    main()
