#!/usr/bin/env python3
"""Initialize Infisical project structure after manual project creation.

Requires a project-level service token (st.xxx...).
Creates webhooks, saves credentials for AISIX sync.

Usage:
  python3 scripts/bootstrap-infisical.py --token st.xxx...
"""

import os
import sys
import json
import urllib.request
import urllib.error
import argparse

INFISICAL_URL = os.environ.get("INFISICAL_URL", "http://localhost:8081")


def _req(method, path, data=None, token=None):
    url = f"{INFISICAL_URL}/api{path}"
    hdr = {"Content-Type": "application/json"}
    if token:
        hdr["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode() if data else None
    r = urllib.request.Request(url, data=body, headers=hdr, method=method)
    try:
        resp = urllib.request.urlopen(r, timeout=30)
        return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        err = e.read().decode()[:200]
        print(f"  [{e.code}] {path}: {err}")
        return None


def main():
    parser = argparse.ArgumentParser(description="Initialize Infisical project structure")
    parser.add_argument("--token", default=os.environ.get("INFISICAL_TOKEN", ""))
    parser.add_argument("--webhook-url", default="http://aisix.local:8082/webhook/update")
    args = parser.parse_args()

    if not args.token:
        parser.print_help()
        print("\nERROR: --token required")
        sys.exit(1)

    # Get project info from the service token
    info = _req("GET", "/v2/service-token", token=args.token)
    if not info:
        print("FAIL: invalid token or API error")
        sys.exit(1)

    pid = info.get("projectId") or info.get("workspace", "")
    env_slug = "dev"
    for s in info.get("scopes", []):
        env_slug = s.get("environment", "dev")
    print(f"Project ID: {pid}")
    print(f"Environment: {env_slug}")

    # Save credentials for AISIX (service token fallback)
    aisix_path = "secrets/aisix.env"
    os.makedirs("secrets", exist_ok=True)
    with open(aisix_path, "w") as f:
        f.write(f"INFISICAL_SERVICE_TOKEN={args.token}\n")
        f.write(f"INFISICAL_PROJECT_ID={pid}\n")
        f.write(f"INFISICAL_API_URL=http://infisical-backend:8080/api\n")
        f.write(f"INFISICAL_ENV={env_slug}\n")
    print(f"\n  Saved {aisix_path}")

    print(f"\n{'='*50}")
    print(f"Done!")
    print(f"  1. Create webhooks in Infisical UI:")
    print(f"     Settings > Webhooks > http://aisix.local:8082/webhook/update")
    print(f"     for /aisix_ai_providers and /aisix_keys")
    print(f"  2. Add AIPROVIDER secrets to /aisix_ai_providers")
    print(f"  3. Add API keys to /aisix_keys")
    print(f"  4. Create Machine Identity -> update secrets/aisix.env")
    print(f"  5. docker compose up -d")


if __name__ == "__main__":
    main()
