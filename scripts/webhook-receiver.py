#!/usr/bin/env python3
"""Webhook receiver for Infisical secret changes with adaptive desync.

Calculates a random delay before processing to avoid thundering-herd when
multiple clusters receive the same webhook.

Delay formula:
  delay = random(0, max(5, api_keys / TOKENS_PER_CLUSTER * 2))
  
  api_keys         — number of API keys in local AISIX (etcd)
  TOKENS_PER_CLUSTER — scaling metric, default 4000 (override via Infisical)

Env:
  WEBHOOK_PORT  — listen port (default 8082)
  WEBHOOK_TOKEN — optional Bearer auth
"""

import os
import sys
import json
import time
import random
import hashlib
import subprocess
import urllib.request
from http.server import HTTPServer, BaseHTTPRequestHandler

SYNC_SCRIPT = "/scripts/sync-providers.py"
PORT = int(os.environ.get("WEBHOOK_PORT", "8082"))
TOKEN = os.environ.get("WEBHOOK_TOKEN", "")
TOKENS_PER_CLUSTER_DEFAULT = 4000


def _infisical_secret(key):
    """Read a single secret value from Infisical's root path."""
    cid = os.environ.get("INFISICAL_CLIENT_ID", "")
    csec = os.environ.get("INFISICAL_CLIENT_SECRET", "")
    ws = os.environ.get("INFISICAL_PROJECT_ID", "")
    api = os.environ.get("INFISICAL_API_URL", "http://infisical-backend:8080/api")
    if not all([cid, csec, ws]):
        return None
    try:
        body = json.dumps({"clientId": cid, "clientSecret": csec}).encode()
        r = urllib.request.Request(api + "/v1/auth/universal-auth/login", data=body, headers={"Content-Type": "application/json"})
        token = json.loads(urllib.request.urlopen(r, timeout=10).read())["accessToken"]
        hdr = {"Authorization": "Bearer " + token}
        url = f"{api}/v4/secrets?environment=dev&projectId={ws}&secretPath=/"
        r2 = urllib.request.Request(url, headers=hdr)
        for s in json.loads(urllib.request.urlopen(r2, timeout=10).read()).get("secrets", []):
            if s["secretKey"] == key:
                return s["secretValue"]
    except Exception:
        pass
    return None


def _key_count():
    """Number of API keys in AISIX via Admin API."""
    aisix_url = os.environ.get("AISIX_ADMIN_URL", "http://aisix:3001")
    aisix_key = os.environ.get("AISIX_ADMIN_KEY", "admin-local-change-me")
    try:
        r = urllib.request.Request(
            f"{aisix_url}/admin/v1/apikeys",
            headers={"Authorization": f"Bearer {aisix_key}"}
        )
        return len(json.loads(urllib.request.urlopen(r, timeout=5).read()))
    except Exception:
        return 0


def _compute_delay():
    """Calculate adaptive delay before sync."""
    keys = _key_count()
    tpc = _infisical_secret("TOKENS_PER_CLUSTER")
    if tpc and tpc.isdigit():
        tpc = int(tpc)
    else:
        tpc = TOKENS_PER_CLUSTER_DEFAULT
    max_delay = max(5, keys / tpc * 2)
    delay = random.uniform(0, max_delay)
    print(f"[webhook] keys={keys} tpc={tpc} delay={delay:.1f}s / {max_delay:.1f}s", flush=True)
    return delay


def run_sync(trigger):
    delay = _compute_delay()
    if delay > 1:
        print(f"[webhook] waiting {delay:.1f}s", flush=True)
        time.sleep(delay)
    print(f"[webhook] running sync ({trigger})", flush=True)
    try:
        result = subprocess.run([sys.executable, SYNC_SCRIPT], capture_output=True, text=True, timeout=180)
        for line in result.stdout.splitlines():
            print(f"[sync] {line}", flush=True)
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
        body = self.rfile.read(int(self.headers.get("Content-Length", 0))) or b""
        run_sync(f"webhook: {body[:100]}")

    def log_message(self, fmt, *args): pass


def main():
    print(f"[webhook] listening on :{PORT}", flush=True)
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
