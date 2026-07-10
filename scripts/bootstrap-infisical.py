#!/usr/bin/env python3
"""Bootstrap Infisical: create admin, project, folders, secrets, webhooks.

Run after Infisical is started but before any manual UI registration.

Usage:
  python3 scripts/bootstrap-infisical.py \
    --email admin@example.com \
    --password "strong-password" \
    --org "My Org"

Environment (fallback):
  INFISICAL_ADMIN_EMAIL, INFISICAL_ADMIN_PASSWORD, INFISICAL_ORG
"""

import os
import sys
import json
import time
import base64
import secrets as pysecrets
import urllib.request
import urllib.error
import hashlib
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


def wait_ready():
    print("  Waiting for Infisical to be ready...")
    for i in range(30):
        try:
            r = _req("GET", "/v1/status")
            if r:
                print("  Infisical ready")
                return True
        except Exception:
            pass
        time.sleep(2)
    print("  FAIL: Infisical not ready after 60s")
    return False


def bootstrap(email, password, org):
    print(f"\n=== Bootstrapping Infisical ===")
    r = _req("POST", "/v1/admin/bootstrap", {
        "email": email,
        "password": password,
        "organization": org,
    })
    if not r:
        print("  (may already be bootstrapped, trying to continue...)")
        return None
    token = r.get("identity", {}).get("credentials", {}).get("token", "")
    org_id = r.get("organization", {}).get("id", "")
    print(f"  Admin: {email}")
    print(f"  Org:   {org} ({org_id})")
    print(f"  Token: {token[:40]}...")
    return {"token": token, "org_id": org_id, **r}


def create_project(token, name="AI Keys"):
    print(f"\n=== Creating project: {name} ===")
    r = _req("POST", "/v1/projects", {
        "projectName": name,
        "type": "secret-manager",
        "slug": name.lower().replace(" ", "-"),
    }, token)
    if not r:
        # Fallback: try to find existing project
        r2 = _req("GET", "/v1/workspace", token=token)
        if r2 and r2.get("workspaces"):
            for ws in r2["workspaces"]:
                if ws["name"] == name:
                    print(f"  Found existing: {ws['id']}")
                    return ws["id"]
        return None
    pid = r.get("projectId", r.get("id", ""))
    print(f"  Project ID: {pid}")
    return pid


def create_secrets(token, project_id, folder, secrets_list):
    print(f"\n=== Adding secrets to {folder} ===")
    env_id = get_env_id(token, project_id)
    if not env_id:
        return
    for key, value in secrets_list:
        # Create folder by adding a secret with the path
        payload = {
            "workspaceId": project_id,
            "environment": env_id,
            "type": "shared",
            "secretKey": key,
            "secretValue": value,
            "secretPath": folder,
        }
        try:
            _req("POST", f"/v3/secrets/{key}?workspaceId={project_id}&environment={env_id}&type=shared&secretPath={folder}", payload, token)
        except:
            _req("POST", f"/v3/secrets?workspaceId={project_id}&environment={env_id}", payload, token)
        print(f"  {key} = {value[:20]}...")


def get_env_id(token, project_id):
    r = _req("GET", f"/v1/workspace/{project_id}", token=token)
    if r:
        for e in r.get("environments", []):
            if e.get("slug") == "dev":
                return e["id"]
    return None


def create_webhook(token, project_id, env_id, url, path):
    print(f"\n=== Creating webhook: {path} ===")
    payload = {
        "url": url,
        "environment": env_id,
        "projectId": project_id,
        "secretPath": path,
        "type": "general",
        "eventsFilter": [{"eventName": "secrets.modified"}],
    }
    r = _req("POST", f"/v1/webhooks?projectId={project_id}", payload, token)
    if r:
        print(f"  Webhook created for {path}")


def create_machine_identity(token, org_id, project_id):
    print(f"\n=== Creating Machine Identity ===")
    # Create identity
    r = _req("POST", "/v1/identities", {
        "name": "aisix",
        "organizationId": org_id,
    }, token)
    if not r:
        print("  FAIL: create identity")
        return None
    ident_id = r.get("identity", {}).get("id", r.get("id", ""))
    print(f"  Identity ID: {ident_id}")

    # Add universal auth
    client_secret = pysecrets.token_hex(32)
    r2 = _req("POST", f"/v1/identities/{ident_id}/auth/universal-auth", {
        "clientSecret": client_secret,
    }, token)
    if not r2:
        print("  FAIL: add auth method")
        return None
    client_id = r2.get("clientId", "")
    print(f"  client-id: {client_id}")

    # Add to project as member
    _req("POST", "/v1/workspace/{}/memberships".format(project_id), {
        "identityId": ident_id,
        "role": "member",
        "projectId": project_id,
    }, token)

    return {"id": ident_id, "client_id": client_id, "client_secret": client_secret}


def save_aisix_env(creds, project_id):
    path = "secrets/aisix.env"
    content = f"""# Auto-generated by bootstrap-infisical.py
INFISICAL_CLIENT_ID={creds['client_id']}
INFISICAL_CLIENT_SECRET={creds['client_secret']}
INFISICAL_PROJECT_ID={project_id}
INFISICAL_API_URL=http://infisical-backend:8080/api
INFISICAL_ENV=dev
"""
    with open(path, "w") as f:
        f.write(content)
    print(f"\n  Saved {path}")
    print(f"  INFISICAL_CLIENT_ID={creds['client_id']}")
    print(f"  INFISICAL_CLIENT_SECRET={creds['client_secret']}")


def main():
    parser = argparse.ArgumentParser(description="Bootstrap Infisical")
    parser.add_argument("--email", default=os.environ.get("INFISICAL_ADMIN_EMAIL", "admin@example.com"))
    parser.add_argument("--password", default=os.environ.get("INFISICAL_ADMIN_PASSWORD", ""))
    parser.add_argument("--org", default=os.environ.get("INFISICAL_ORG", "AI Project"))
    parser.add_argument("--project", default="AI Keys")
    parser.add_argument("--webhook-url", default="http://aisix.local:8082/webhook/update")
    parser.add_argument("--api-key", default="test-key",
                        help="Plaintext key for /aisix_keys (default: test-key)")
    args = parser.parse_args()

    if not args.password:
        print("ERROR: --password is required (or set INFISICAL_ADMIN_PASSWORD)")
        sys.exit(1)

    if not wait_ready():
        sys.exit(1)

    # Step 1: Bootstrap
    boot = bootstrap(args.email, args.password, args.org)
    if not boot:
        print("Trying to continue with existing admin...")
        # Try to create a service token or use admin token
        sys.exit(1)

    token = boot["token"]
    org_id = boot["organization"]["id"]

    # Step 2: Create project
    project_id = create_project(token, args.project)
    if not project_id:
        print("FAIL: no project")
        sys.exit(1)

    # Wait a bit for project to settle
    time.sleep(2)

    # Step 3: Create AIPROVIDER secrets
    create_secrets(token, project_id, "/aisix_ai_providers", [
        ("AIPROVIDER__OPENCODE_GO_API_BASE", "https://opencode.ai/zen/go/v1/"),
        ("AIPROVIDER__OPENCODE_GO_API_KEY", "sk-..."),
        ("AIPROVIDER__OPENCODE_GO_ADAPTER", "openai"),
        ("AIPROVIDER__OPENCODE_GO_MODELS", "deepseek-v4-flash,minimax-m3"),
    ])

    # Step 4: Create API key
    create_secrets(token, project_id, "/aisix_keys", [
        ("test-key", args.api_key),
    ])

    # Step 5: Create Machine Identity
    creds = create_machine_identity(token, org_id, project_id)
    if not creds:
        print("FAIL: machine identity")
        sys.exit(1)

    # Step 6: Save aisix.env
    save_aisix_env(creds, project_id)

    # Step 7: Create webhooks
    env_id = get_env_id(token, project_id)
    if env_id:
        for path in ["/aisix_ai_providers", "/aisix_keys"]:
            create_webhook(token, project_id, env_id, args.webhook_url, path)
    else:
        print("WARN: no env ID found, skipping webhooks")

    print(f"\n{'='*50}")
    print(f"Bootstrap complete!")
    print(f"  Admin: {args.email} / {args.password}")
    print(f"  Open:  {INFISICAL_URL}")
    print(f"  Then:  docker compose up -d")


if __name__ == "__main__":
    main()
