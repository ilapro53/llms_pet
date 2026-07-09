#!/usr/bin/env python3
"""Minimal webhook receiver for Infisical secret change notifications.

Listens for POST requests and runs sync-providers.py on each trigger.
"""

import os
import sys
import json
import subprocess
from http.server import HTTPServer, BaseHTTPRequestHandler

SYNC_SCRIPT = "/scripts/sync-providers.py"
PORT = int(os.environ.get("WEBHOOK_PORT", "8082"))
TOKEN = os.environ.get("WEBHOOK_TOKEN", "")


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        # Optional token check
        if TOKEN:
            auth = self.headers.get("Authorization", "")
            if not auth.startswith("Bearer " + TOKEN):
                self.send_response(401)
                self.end_headers()
                self.wfile.write(b"unauthorized")
                return

        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len) if content_len else b""
        self.send_response(200)
        self.end_headers()

        print(f"[webhook] triggered (body: {body[:200]})")
        self.wfile.write(b"ok")

        # Run sync in background
        result = subprocess.run(
            [sys.executable, SYNC_SCRIPT],
            capture_output=True, text=True, timeout=120
        )
        for line in result.stdout.splitlines():
            print(f"[sync] {line}")
        if result.returncode != 0:
            print(f"[webhook] sync failed (exit {result.returncode})")

    def log_message(self, fmt, *args):
        pass  # Quiet


def main():
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"[webhook] listening on :{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
