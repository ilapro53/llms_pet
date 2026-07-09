#!/usr/bin/env python3
"""
Sync AI providers from Infisical to AISIX.

Reads AIPROVIDER__* variables from environment and creates/updates
providers in AISIX.

Usage:
  infisical run -- python3 scripts/sync-providers.py
  # or
  export $(infisical export --format=dotenv-export)
  python3 scripts/sync-providers.py
  # or just set vars in shell and run

Naming convention:
  AIPROVIDER__<NAME>_API_BASE    = https://...
  AIPROVIDER__<NAME>_API_KEY     = sk-...
  AIPROVIDER__<NAME>_ADAPTER     = openai | anthropic | bedrock | ...
  AIPROVIDER__<NAME>_MODELS      = gpt-4o,claude-3,deepseek-v4-flash
"""

import os
import re
import sys
import json
import hashlib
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


def _sync_aisix_keys():
    """Fetch secrets from Infisical /aisix_keys folder and create API keys."""
    cid = os.environ.get("INFISICAL_CLIENT_ID", "")
    csec = os.environ.get("INFISICAL_CLIENT_SECRET", "")
    ws = os.environ.get("INFISICAL_PROJECT_ID", "")
    api = os.environ.get("INFISICAL_API_URL", "http://infisical-backend:8080/api")
    env = os.environ.get("INFISICAL_ENV", "dev")
    if not all([cid, csec, ws]):
        return

    try:
        body = json.dumps({"clientId": cid, "clientSecret": csec}).encode()
        r = Request(api + "/v1/auth/universal-auth/login", data=body, headers=HEADERS)
        token = json.loads(urlopen(r).read())["accessToken"]
        hdr = {**HEADERS, "Authorization": f"Bearer {token}"}

        url = f"{api}/v4/secrets?environment={env}&projectId={ws}&secretPath=/aisix_keys"
        r2 = Request(url, headers=hdr)
        data = json.loads(urlopen(r2).read())
        folder_secrets = data.get("secrets", [])

        # Collect models from AIPROVIDER env vars AND from root Infisical secrets
        all_models = set()
        pattern = re.compile(r"^AIPROVIDER__(.+)_MODELS$", re.IGNORECASE)
        for key, value in os.environ.items():
            m = pattern.match(key)
            if m:
                for model in value.split(","):
                    m_name = model.strip()
                    if m_name:
                        all_models.add(m_name)
        # Also fetch root secrets from Infisical to get models if env vars not available
        try:
            root_url = f"{api}/v4/secrets?environment={env}&projectId={ws}&secretPath=/"
            r3 = Request(root_url, headers=hdr)
            root_data = json.loads(urlopen(r3).read())
            for s in root_data.get("secrets", []):
                m = pattern.match(s["secretKey"])
                if m:
                    for model in s["secretValue"].split(","):
                        m_name = model.strip()
                        if m_name:
                            all_models.add(m_name)
        except Exception:
            pass

        if not folder_secrets:
            return

        existing_keys = _aisix("GET", "/admin/v1/apikeys") or []
        folder_hashes = set()

        for s in folder_secrets:
            plain = s["secretValue"]
            key_hash = hashlib.sha256(plain.encode()).hexdigest()
            folder_hashes.add(key_hash)
            payload = {"key_hash": key_hash, "allowed_models": sorted(all_models)}
            match = [k for k in existing_keys if k["value"]["key_hash"] == key_hash]
            if match:
                _aisix("PUT", f"/admin/v1/apikeys/{match[0]['id']}", payload)
            else:
                _aisix("POST", "/admin/v1/apikeys", payload)
            print(f"  Sync'd API key: {s['secretKey']} ({len(all_models)} models)")

        # Remove keys that were from aisix_keys but no longer in folder
        for k in existing_keys:
            kh = k["value"]["key_hash"]
            if kh not in folder_hashes:
                # Check if this key was previously in /aisix_keys (no way to know)
                # Skip deletion for now — only remove if explicitly named
                pass
    except Exception as e:
        print(f"  Sync aisix_keys failed: {e}")


# ── Main ──────────────────────────────────────────────


def main():
    pattern = re.compile(r"^AIPROVIDER__(.+)_(API_BASE|API_KEY|ADAPTER|MODELS)$", re.IGNORECASE)
    providers = defaultdict(dict)

    for key, value in os.environ.items():
        m = pattern.match(key)
        if m:
            name, field = m.group(1).lower(), m.group(2).lower()
            providers[name][field] = value

    if not providers:
        print("No AIPROVIDER__* variables found in environment.")
        print("Syncing API keys from /aisix_keys folder...")
        _sync_aisix_keys()
        return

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

    # Create API key if AIPROVIDER_API_KEY is set (plaintext, hashed on-the-fly)
    api_key_plain = os.environ.get("AIPROVIDER_API_KEY", "")
    if api_key_plain:
        key_hash = hashlib.sha256(api_key_plain.encode()).hexdigest()
        all_models = set()
        for config in providers.values():
            for m in config.get("models", "").split(","):
                m = m.strip()
                if m:
                    all_models.add(m)
        if all_models:
            payload = {
                "key_hash": key_hash,
                "allowed_models": sorted(all_models),
            }
            # Check if key with this hash already exists
            existing_keys = _aisix("GET", "/admin/v1/apikeys") or []
            match = [k for k in existing_keys if k["value"]["key_hash"] == key_hash]
            if match:
                kid = match[0]["id"]
                _aisix("PUT", f"/admin/v1/apikeys/{kid}", payload)
                print(f"  Updated API key: {kid} ({len(all_models)} models)")
            else:
                result = _aisix("POST", "/admin/v1/apikeys", payload)
                kid = result["id"] if result else None
                print(f"  Created API key: {kid} ({len(all_models)} models)")


if __name__ == "__main__":
    main()
