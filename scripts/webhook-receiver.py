#!/usr/bin/env python3
#!/usr/bin/env python3
"""Webhook receiver for Infisical secret changes.

Listens on WEBHOOK_PORT for POST /webhook/update.
Syncs providers and API keys from Infisical to AISIX.

To avoid thundering-herd on Infisical when multiple clusters receive
the same webhook, a random delay (0..SYNC_MAX_DELAY) is added before
processing. Increase the delay for larger deployments.

  SYNC_MAX_DELAY — max random delay in seconds (default 0, no delay)
  WEBHOOK_PORT  — listen port (default 8082)
  WEBHOOK_TOKEN — optional Bearer token for incoming requests
"""

import os
import sys
import random
import subprocess
from http.server import HTTPServer, BaseHTTPRequestHandler

SYNC_SCRIPT = "/scripts/sync-providers.py"
PORT = int(os.environ.get("WEBHOOK_PORT", "8082"))
TOKEN = os.environ.get("WEBHOOK_TOKEN", "")
MAX_DELAY = float(os.environ.get("SYNC_MAX_DELAY", "0"))


def run_sync(trigger):
    if MAX_DELAY > 0:
        delay = random.uniform(0, MAX_DELAY)
        print(f"[webhook] delaying {delay:.1f}s / {MAX_DELAY}s", flush=True)
        import time
        time.sleep(delay)
    print(f"[webhook] running sync ({trigger})", flush=True)
    try:
        result = subprocess.run([sys.executable, SYNC_SCRIPT], capture_output=True, text=True, timeout=120)
        for line in result.stdout.splitlines():
            print(f"[sync] {line}")
        if result.returncode != 0:
            print(f"[webhook] sync failed (exit {result.returncode})")
    except Exception as e:
        print(f"[webhook] sync error: {e}")


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if TOKEN:
            auth = self.headers.get("Authorization", "")
            if not auth.startswith("Bearer " + TOKEN):
                self.send_response(401); self.end_headers(); return
        self.send_response(200); self.end_headers()
        self.wfile.write(b"ok")
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len) if content_len else b""
        run_sync(f"webhook: {body[:100]}")

    def log_message(self, fmt, *args):
        pass


def main():
    print(f"[webhook] listening on :{PORT}", flush=True)
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
