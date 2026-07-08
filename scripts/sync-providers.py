#!/usr/bin/env python3
"""
Sync AI providers from Infisical to AISIX.

Two modes:
  1. Via env vars:  AIPROVIDER__<NAME>_API_BASE=...
  2. Via Infisical API (preferred):
       Set INFISICAL_CLIENT_ID + INFISICAL_CLIENT_SECRET + INFISICAL_PROJECT (workspace ID)
       Script fetches secrets from Infisical automatically.

Naming convention in Infisical:
  AIPROVIDER__<NAME>_API_BASE    = https://...
  AIPROVIDER__<NAME>_API_KEY     = sk-...
  AIPROVIDER__<NAME>_ADAPTER     = openai | anthropic | bedrock | ...
  AIPROVIDER__<NAME>_MODELS      = gpt-4o,claude-3,deepseek-v4-flash
"""

import os
import re
import sys
import json
from collections import defaultdict
from urllib.request import Request, urlopen
from urllib.error import HTTPError

AISIX_ADMIN = os.getenv("AISIX_ADMIN_URL", "http://localhost:3001")
AISIX_ADMIN_KEY = os.getenv("AISIX_ADMIN_KEY", "admin-local-change-me")

HEADERS = {"Content-Type": "application/json"}

AISIX_HEADERS = {
    "Authorization": f"Bearer {AISIX_ADMIN_KEY}",
    "Content-Type": "application/json",
}


# ── Infisical API ─────────────────────────────────────

INFISICAL_URL = os.getenv("INFISICAL_URL", "http://localhost:8081/api")


def infisical_auth():
    cid = os.getenv("INFISICAL_CLIENT_ID")
    csecret = os.getenv("INFISICAL_CLIENT_SECRET")
    if not cid or not csecret:
        return None
    body = json.dumps({"clientId": cid, "clientSecret": csecret}).encode()
    req = Request(f"{INFISICAL_URL}/v1/auth/universal-auth/login", data=body, headers=HEADERS)
    try:
        with urlopen(req) as resp:
            return json.loads(resp.read())["accessToken"]
    except HTTPError as e:
        print(f"  Infisical auth failed: {e.code} {e.read().decode()[:200]}")
        return None


def infisical_secrets(token):
    project = os.getenv("INFISICAL_PROJECT")
    env = os.getenv("INFISICAL_ENV", "dev")
    if not project or not token:
        return {}
    headers = {**HEADERS, "Authorization": f"Bearer {token}"}
    req = Request(f"{INFISICAL_URL}/v3/secrets?environment={env}&workspaceId={project}", headers=headers)
    try:
        with urlopen(req) as resp:
            data = json.loads(resp.read())
            return {s["secretKey"]: s["secretValue"] for s in data.get("secrets", [])}
    except HTTPError as e:
        print(f"  Infisical fetch failed: {e.code} {e.read().decode()[:200]}")
        return {}


# ── AISIX Admin API ────────────────────────────────────


def _aisix(method, path, body=None):
    data = json.dumps(body).encode() if body else None
    req = Request(f"{AISIX_ADMIN}{path}", data=data, headers=AISIX_HEADERS, method=method)
    try:
        with urlopen(req) as resp:
            return json.loads(resp.read())
    except HTTPError as e:
        print(f"  ERROR {method} {path}: {e.code} {e.read().decode()[:200]}")
        return None


def list_provider_keys():
    return _aisix("GET", "/admin/v1/provider_keys") or []


def list_models():
    return _aisix("GET", "/admin/v1/models") or []


def create_provider_key(name, api_base, adapter, secret):
    payload = {
        "display_name": name,
        "provider": adapter if adapter else "custom",
        "api_base": api_base,
        "adapter": adapter if adapter else "openai",
        "secret": secret,
    }
    existing = [p for p in list_provider_keys() if p["value"]["display_name"] == name]
    if existing:
        pid = existing[0]["id"]
        _aisix("PUT", f"/admin/v1/provider_keys/{pid}", payload)
        print(f"  Updated provider: {name} ({pid})")
        return pid
    else:
        result = _aisix("POST", "/admin/v1/provider_keys", payload)
        pid = result["id"] if result else None
        print(f"  Created provider: {name} ({pid})")
        return pid


def ensure_model(display_name, provider_name, model_name, provider_key_id):
    payload = {
        "display_name": display_name,
        "provider": provider_name,
        "model_name": model_name,
        "provider_key_id": provider_key_id,
    }
    existing = [m for m in list_models() if m["value"]["display_name"] == display_name]
    if existing:
        mid = existing[0]["id"]
        _aisix("PUT", f"/admin/v1/models/{mid}", payload)
        print(f"  Updated model: {display_name} ({mid})")
    else:
        result = _aisix("POST", "/admin/v1/models", payload)
        mid = result["id"] if result else None
        print(f"  Created model: {display_name} ({mid})")


# ── Main ──────────────────────────────────────────────


def get_secrets():
    token = infisical_auth()
    if token:
        print("  Fetching secrets from Infisical API...")
        return infisical_secrets(token)
    print("  Reading secrets from environment variables...")
    return {**os.environ}


def parse_providers(secrets):
    pattern = re.compile(r"^AIPROVIDER__(.+)_(API_BASE|API_KEY|ADAPTER|MODELS)$", re.IGNORECASE)
    providers = defaultdict(dict)
    for key, value in secrets.items():
        m = pattern.match(key)
        if m:
            name, field = m.group(1).lower(), m.group(2).lower()
            providers[name][field] = value
    return providers


def main():
    secrets = get_secrets()
    providers = parse_providers(secrets)

    if not providers:
        print("No AIPROVIDER__* variables found.")
        print()
        print("Either:")
        print("  a) Set INFISICAL_CLIENT_ID + INFISICAL_CLIENT_SECRET + INFISICAL_PROJECT (workspace ID)")
        print("     Script will fetch from Infisical API.")
        print("  b) Export secrets to environment first:")
        print('     export $(infisical export --format=dotenv-export)')
        print("     python3 scripts/sync-providers.py")
        sys.exit(1)

    for name, config in sorted(providers.items()):
        api_base = config.get("api_base") or config.get("API_BASE")
        api_key = config.get("api_key") or config.get("API_KEY")
        adapter = config.get("adapter") or config.get("ADAPTER") or "openai"
        models_raw = config.get("models") or config.get("MODELS") or ""

        if not api_base or not api_key:
            print(f"  Skipping {name}: missing API_BASE or API_KEY")
            continue

        print(f"\nProvider: {name} ({adapter})")
        print(f"  API: {api_base}")
        models = [m.strip() for m in models_raw.split(",") if m.strip()]

        pk_id = create_provider_key(name, api_base, adapter, api_key)
        if not pk_id:
            continue

        for model_name in models:
            ensure_model(model_name, adapter, model_name, pk_id)


if __name__ == "__main__":
    main()
