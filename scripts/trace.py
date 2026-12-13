#!/usr/bin/env python3
"""trace.py - tiny recording forward proxy so evidence exists by construction.

A finding should be bound to the exact request/response, not to a model retyping it.
Point the agent's http_proxy at this and every HTTP request is forwarded and logged
to state/traffic.jsonl: method, url, status, request/response body sha256, sizes,
timestamp. CONNECT (https) is tunnelled and the host is logged (body not readable
without a MITM CA).

Usage:
  python3 scripts/trace.py --target acme --port 8899          # run in background
  export http_proxy=http://127.0.0.1:8899
  curl -s http://example.com/api/user/1   # gets logged

Then cite the traffic row in the finding, not a paste:
  python3 scripts/trace.py --target acme --show 5
"""
import argparse
import hashlib
import json
import os
import socket
import sys
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def h(data):
    return hashlib.sha256(data or b"").hexdigest()[:16]


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def make_handler(log_path):
    class Proxy(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _log(self, row):
            os.makedirs(os.path.dirname(log_path), exist_ok=True)
            with open(log_path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, sort_keys=True) + "\n")

        def do_CONNECT(self):
            # https tunnel: log the host, then pipe bytes through
            host, _, port = self.path.partition(":")
            port = int(port or 443)
            self._log({"ts": now(), "method": "CONNECT", "url": self.path, "status": "tunnel"})
            try:
                upstream = socket.create_connection((host, port), timeout=15)
            except OSError:
                self.send_error(502)
                return
            self.send_response(200, "Connection Established")
            self.end_headers()
            self.connection.settimeout(15)
            for sock in (self.connection, upstream):
                pass
            try:
                while True:
                    data = self.connection.recv(65536)
                    if not data:
                        break
                    upstream.sendall(data)
                    resp = upstream.recv(65536)
                    self.connection.sendall(resp)
            except OSError:
                pass
            finally:
                upstream.close()

        def _proxy(self, method):
            length = int(self.headers.get("Content-Length", 0) or 0)
            body = self.rfile.read(length) if length else b""
            url = self.path
            try:
                req = urllib.request.Request(url, data=body if body else None, method=method,
                                             headers={k: v for k, v in self.headers.items()
                                                      if k.lower() not in ("host", "proxy-connection", "content-length")})
                with urllib.request.urlopen(req, timeout=30) as r:
                    resp = r.read()
                    status = r.status
            except Exception as exc:  # noqa: BLE001
                self._log({"ts": now(), "method": method, "url": url, "status": "error", "error": str(exc)[:120]})
                self.send_error(502)
                return
            self._log({"ts": now(), "method": method, "url": url, "status": status,
                       "req_sha": h(body), "req_len": len(body),
                       "resp_sha": h(resp), "resp_len": len(resp)})
            self.send_response(status)
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)

        def do_GET(self):
            self._proxy("GET")

        def do_POST(self):
            self._proxy("POST")

        def do_PUT(self):
            self._proxy("PUT")

        def do_PATCH(self):
            self._proxy("PATCH")

        def do_DELETE(self):
            self._proxy("DELETE")

        def log_message(self, *a):
            pass

    return Proxy


def main():
    ap = argparse.ArgumentParser(description="recording forward proxy for evidence")
    ap.add_argument("--target")
    ap.add_argument("--base", default="~/recon")
    ap.add_argument("--port", type=int, default=8899)
    ap.add_argument("--show", type=int, help="print the last N traffic rows and exit")
    args = ap.parse_args()
    if not args.target:
        print("--target required", file=sys.stderr)
        return 2
    d = os.path.join(os.path.expanduser(args.base), args.target)
    log_path = os.path.join(d, "state", "traffic.jsonl")
    if args.show:
        rows = []
        if os.path.isfile(log_path):
            rows = [json.loads(x) for x in open(log_path, encoding="utf-8", errors="replace") if x.strip()]
        for r in rows[-args.show:]:
            print(json.dumps(r, sort_keys=True))
        return 0
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(log_path))
    print(f"recording proxy on http://127.0.0.1:{args.port} -> {log_path}")
    print("export http_proxy=http://127.0.0.1:%d" % args.port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())