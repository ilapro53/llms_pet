#!/usr/bin/env python3
"""Webhook receiver + poller for Infisical secret changes.

Listens on WEBHOOK_PORT for POST /webhook/update (triggered manually or via
Infisical test button). Also polls Infisical every POLL_INTERVAL seconds.
"""

import os
import sys
import json
import time
import hashlib
import subprocess
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler

SYNC_SCRIPT = "/scripts/sync-providers.py"
PORT = int(os.environ.get("WEBHOOK_PORT", "8082"))
TOKEN = os.environ.get("WEBHOOK_TOKEN", "")
POLL_INTERVAL = int(os.environ.get("POLL_INTERVAL", "90"))

_last_hash = ""


def poll_loop():
    global _last_hash
    from urllib.request import Request, urlopen
    cid = os.environ.get("INFISICAL_CLIENT_ID", "")
    csec = os.environ.get("INFISICAL_CLIENT_SECRET", "")
    ws = os.environ.get("INFISICAL_PROJECT_ID", "")
    api = os.environ.get("INFISICAL_API_URL", "http://infisical-backend:8080/api")
    if not all([cid, csec, ws]):
        return
    while True:
        try:
            body = json.dumps({"clientId": cid, "clientSecret": csec}).encode()
            r = Request(api + "/v1/auth/universal-auth/login", data=body, headers={"Content-Type":"application/json"})
            token = json.loads(urlopen(r, timeout=10).read())["accessToken"]
            hdr = {"Authorization": "Bearer " + token}
            r2 = Request(f"{api}/v4/secrets?environment=dev&projectId={ws}", headers=hdr)
            data = json.loads(urlopen(r2, timeout=10).read())
            h = hashlib.md5(json.dumps(data, sort_keys=True).encode()).hexdigest()
            if _last_hash and h != _last_hash:
                print("[webhook] poll: secrets changed", flush=True)
                run_sync("poll")
            _last_hash = h
        except Exception:
            pass
        time.sleep(POLL_INTERVAL)


def run_sync(trigger):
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
    t = threading.Thread(target=poll_loop, daemon=True)
    t.start()
    print(f"[webhook] listening on :{PORT}, poll every {POLL_INTERVAL}s", flush=True)
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
