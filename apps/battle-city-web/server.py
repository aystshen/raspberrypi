#!/usr/bin/env python3
"""Zero-dependency static server for the Battle City LAN edition."""

from __future__ import annotations

import argparse
import os
import posixpath
import socket
import sys
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit


class GameRequestHandler(SimpleHTTPRequestHandler):
    server_version = "BattleCityLAN/1.0"
    protocol_version = "HTTP/1.1"

    def __init__(self, *args, directory: str, **kwargs):
        super().__init__(*args, directory=directory, **kwargs)

    def do_GET(self) -> None:
        if urlsplit(self.path).path == "/healthz":
            payload = b"ok\n"
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        super().do_GET()

    def translate_path(self, path: str) -> str:
        split_path = urlsplit(path).path
        clean = unquote(split_path)
        parts = [part for part in posixpath.normpath(clean).split("/") if part]
        if any(part.startswith(".") for part in parts):
            return os.path.join(self.directory, "__missing__")
        return super().translate_path(path)

    def end_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self'; "
            "script-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'self'",
        )
        request_path = urlsplit(self.path).path
        if request_path == "/healthz":
            self.send_header("Cache-Control", "no-store")
        elif request_path.endswith((".html", ".js", ".css", ".json")) or request_path == "/":
            self.send_header("Cache-Control", "no-cache")
        else:
            self.send_header("Cache-Control", "public, max-age=3600")
        super().end_headers()

    def log_message(self, fmt: str, *args) -> None:
        sys.stdout.write(
            "%s - - [%s] %s\n"
            % (self.address_string(), self.log_date_time_string(), fmt % args)
        )


class DualStackHTTPServer(ThreadingHTTPServer):
    address_family = socket.AF_INET6

    def server_bind(self) -> None:
        self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Serve Battle City on a LAN.")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--root", default=os.path.dirname(os.path.abspath(__file__)))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = os.path.abspath(args.root)
    if not os.path.isfile(os.path.join(root, "index.html")):
        print(f"index.html not found in {root}", file=sys.stderr)
        return 2

    def handler(*handler_args, **handler_kwargs):
        return GameRequestHandler(*handler_args, directory=root, **handler_kwargs)

    server_class = DualStackHTTPServer if args.host == "::" else ThreadingHTTPServer
    httpd = server_class((args.host, args.port), handler)
    httpd.daemon_threads = True
    print(f"Battle City LAN edition: http://{args.host}:{args.port}/", flush=True)
    print(f"Serving: {root}", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
