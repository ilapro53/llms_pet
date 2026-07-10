#!/usr/bin/env python3
"""Initialize Infisical project structure: folders, secrets, MI, webhooks.

Requires an existing admin user and an INFISICAL_TOKEN (service token or
instance admin token) with organization-level permissions.

Usage:
  export INFISICAL_TOKEN=st.xxx...
  python3 scripts/bootstrap-infisical.py
"""

import os
import sys
import json
import time
import secrets as pysecrets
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
        err = e.read().decode()[:300]
        print(f"  FAIL [{e.code}] {path}: {err}")
        return None


def get_org_id(token):
    r = _req("GET", "/v1/organizations", token=token)
    if r and r.get("organizations"):
        return r["organizations"][0]["id"]
    return None


def create_project(token, name):
    print(f"  Creating project: {name}")
    r = _req("POST", "/v1/projects", {
        "projectName": name,
        "type": "secret-manager",
        "slug": name.lower().replace(" ", "-"),
    }, token)
    if r:
        pid = r.get("projectId", "")
        print(f"  Project ID: {pid}")
        return pid
    # Maybe already exists
    r2 = _req("GET", "/v1/workspace", token=token)
    if r2:
        for ws in r2.get("workspaces", []):
            if ws["name"] == name:
                print(f"  Found existing: {ws['id']}")
                return ws["id"]
    return None


def add_secret(token, project_id, folder, key, value):
    time.sleep(0.5)
    # Try POST; if fails (secret already exists), try PATCH
    payload = {
        "workspaceId": project_id,
        "environment": "dev",
        "type": "shared",
        "secretKey": key,
        "secretValue": value,
        "secretPath": folder,
    }
    r = _req("POST", f"/v3/secrets?workspaceId={project_id}&environment=dev&type=shared&secretPath={folder}",
             payload, token)
    if not r:
        r = _req("PATCH", f"/v3/secrets/{key}?workspaceId={project_id}&environment=dev&type=shared&secretPath={folder}",
                 payload, token)
    if r:
        print(f"    {key} = {value[:20]}...")


def create_webhook(token, project_id, env_id, url, path):
    r = _req("POST", f"/v1/webhooks?projectId={project_id}", {
        "url": url,
        "environment": env_id,
        "projectId": project_id,
        "secretPath": path,
        "type": "general",
        "eventsFilter": [{"eventName": "secrets.modified"}],
    }, token)
    if r:
        print(f"  Webhook created: {path}")


def create_machine_identity(token, org_id, project_id):
    r = _req("POST", "/v1/identities", {
        "name": "aisix",
        "organizationId": org_id,
    }, token)
    if not r:
        return None
    ident_id = r.get("identity", {}).get("id", "")
    print(f"  Identity: {ident_id}")

    # Universal Auth
    client_secret = pysecrets.token_hex(32)
    r2 = _req("POST", f"/v1/identities/{ident_id}/auth/universal-auth",
              {"clientSecret": client_secret}, token)
    client_id = r2.get("clientId", "") if r2 else ""
    print(f"  client-id: {client_id}")

    # Add to project as Member
    _req("POST", f"/v1/workspace/{project_id}/memberships", {
        "identityId": ident_id, "role": "member", "projectId": project_id,
    }, token)

    return {"client_id": client_id, "client_secret": client_secret}


def save_aisix_env(creds, project_id):
    path = "secrets/aisix.env"
    content = (
        f"INFISICAL_CLIENT_ID={creds['client_id']}\n"
        f"INFISICAL_CLIENT_SECRET={creds['client_secret']}\n"
        f"INFISICAL_PROJECT_ID={project_id}\n"
        f"INFISICAL_API_URL=http://infisical-backend:8080/api\n"
        f"INFISICAL_ENV=dev\n"
    )
    with open(path, "w") as f:
        f.write(content)
    print(f"\n  Saved {path}")


def main():
    parser = argparse.ArgumentParser(description="Initialize Infisical project structure")
    parser.add_argument("--token", default=os.environ.get("INFISICAL_TOKEN", ""),
                        help="Infisical service token or instance admin token")
    parser.add_argument("--project", default="AI Keys")
    parser.add_argument("--webhook-url", default="http://aisix.local:8082/webhook/update")
    parser.add_argument("--test-key", default="test-key",
                        help="Plaintext key placed in /aisix_keys")
    args = parser.parse_args()

    if not args.token:
        parser.print_help()
        print("\nERROR: --token required (or set INFISICAL_TOKEN)")
        sys.exit(1)

    token = args.token

    org_id = get_org_id(token)
    if not org_id:
        print("FAIL: can't determine org ID. Is the token valid?")
        sys.exit(1)
    print(f"Org ID: {org_id}")

    project_id = create_project(token, args.project)
    if not project_id:
        print("FAIL: no project")
        sys.exit(1)
    time.sleep(2)

    # Secrets in /aisix_ai_providers
    print("\n  Adding AIPROVIDER secrets to /aisix_ai_providers...")
    for k, v in [
        ("AIPROVIDER__OPENCODE_GO_API_BASE", "https://opencode.ai/zen/go/v1/"),
        ("AIPROVIDER__OPENCODE_GO_API_KEY", "sk-..."),
        ("AIPROVIDER__OPENCODE_GO_ADAPTER", "openai"),
        ("AIPROVIDER__OPENCODE_GO_MODELS", "deepseek-v4-flash,minimax-m3"),
    ]:
        add_secret(token, project_id, "/aisix_ai_providers", k, v)

    # API key in /aisix_keys
    print("\n  Adding API key to /aisix_keys...")
    add_secret(token, project_id, "/aisix_keys", "test-key", args.test_key)

    # Machine Identity
    print("\n  Creating Machine Identity...")
    creds = create_machine_identity(token, org_id, project_id)
    if creds:
        save_aisix_env(creds, project_id)

    # Webhooks
    print("\n  Creating webhooks...")
    env_id = _req("GET", f"/v1/workspace/{project_id}", token=token)
    if env_id and env_id.get("environments"):
        for e in env_id["environments"]:
            if e["slug"] == "dev":
                for path in ["/aisix_ai_providers", "/aisix_keys"]:
                    create_webhook(token, project_id, e["id"], args.webhook_url, path)

    print(f"\nDone. Run: docker compose up -d")


if __name__ == "__main__":
    main()
