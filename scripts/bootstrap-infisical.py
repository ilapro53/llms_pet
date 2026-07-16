#!/usr/bin/env python3
"""Bootstrap Infisical project structure using Machine Identity (Universal Auth).

Creates project, folders, and webhooks from schema. Saves credentials to secrets/aisix.env.

Usage:
  python3 scripts/bootstrap-infisical.py --client-id <id> --client-secret <secret> --environment dev --webhook-schema-path configs/infisical_webhook_examples/local.json
"""

import os
import sys
import json
import urllib.request
import urllib.error
import argparse

try:
    import yaml
except ImportError:
    print("FAIL: PyYAML not installed. Run: pip install pyyaml")
    sys.exit(1)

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
        err = e.read().decode()[:500]
        print(f"  [{e.code}] {method} {path}: {err}")
        return None


def login(client_id, client_secret):
    resp = _req("POST", "/v1/auth/universal-auth/login", {
        "clientId": client_id,
        "clientSecret": client_secret
    })
    if not resp or "accessToken" not in resp:
        print("FAIL: Universal Auth login failed")
        sys.exit(1)
    return resp["accessToken"]


def create_project(token, name):
    resp = _req("POST", "/v1/projects", {"projectName": name}, token=token)
    if not resp or "project" not in resp:
        print("FAIL: project creation failed")
        sys.exit(1)
    project = resp["project"]
    print(f"Project: {project['name']} (ID: {project['id']})")
    return project["id"], project.get("environments", [])


def create_folder(token, project_id, env, folder_name, path="/"):
    resp = _req("POST", "/v1/folders", {
        "name": folder_name,
        "environment": env,
        "workspaceId": project_id,
        "path": path
    }, token=token)
    if resp and "folder" in resp:
        display_path = f"{path.rstrip('/')}/{folder_name}"
        print(f"  Folder: {display_path}")
        return True
    return False


def create_webhook(token, project_id, env, webhook_url, secret_path, events):
    events_filter = [{"eventName": e} for e in events]
    resp = _req("POST", "/v1/webhooks", {
        "projectId": project_id,
        "environment": env,
        "webhookUrl": webhook_url,
        "isDisabled": False,
        "secretPath": secret_path,
        "eventsFilter": events_filter
    }, token=token)
    if resp and "webhook" in resp:
        print(f"  Webhook: {webhook_url} for {secret_path}")
        return True
    return False


def load_webhook_schema(schema_path):
    try:
        with open(schema_path, "r") as f:
            return yaml.safe_load(f)
    except Exception as e:
        print(f"FAIL: cannot load webhook schema: {e}")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Bootstrap Infisical project")
    parser.add_argument("--client-id", required=True)
    parser.add_argument("--client-secret", required=True)
    parser.add_argument("--project-name", default="main_project")
    parser.add_argument("--environment", required=True)
    parser.add_argument("--webhook-schema-path", required=True)
    args = parser.parse_args()

    print("Loading webhook schema...")
    schema = load_webhook_schema(args.webhook_schema_path)
    
    addresses = schema.get("addresses", [])
    global_protocol = schema.get("protocol", "http")
    path = schema.get("path", "")
    secret_paths = schema.get("secret_paths", [])
    events = schema.get("events", ["secrets.modified"])
    
    if not addresses:
        print("FAIL: no addresses in webhook schema")
        sys.exit(1)
    if not secret_paths:
        print("FAIL: no secret_paths in webhook schema")
        sys.exit(1)
    
    total_webhooks = len(addresses) * len(secret_paths)
    print(f"  Will create {total_webhooks} webhooks ({len(addresses)} addresses × {len(secret_paths)} paths)")

    print("Logging in with Universal Auth...")
    token = login(args.client_id, args.client_secret)
    print(f"  Access token obtained (expires in 30 days)")

    print(f"\nCreating project '{args.project_name}'...")
    project_id, envs = create_project(token, args.project_name)

    env_slug = args.environment
    env_ids = {e["slug"]: e["id"] for e in envs}
    if env_slug not in env_ids:
        print(f"FAIL: environment '{env_slug}' not found. Available: {list(env_ids.keys())}")
        sys.exit(1)

    print(f"\nCreating folders in '{env_slug}'...")
    for secret_path in secret_paths:
        folder_name = secret_path.strip("/")
        if folder_name:
            create_folder(token, project_id, env_slug, folder_name, "/")

    print(f"\nCreating webhooks...")
    global_port = schema.get("port")
    for addr in addresses:
        host = addr.get("host", "")
        protocol = addr.get("protocol", global_protocol)
        port_str = f":{global_port}" if global_port else ""
        webhook_url = f"{protocol}://{host}{port_str}{path}"
        
        for secret_path in secret_paths:
            create_webhook(token, project_id, env_slug, webhook_url, secret_path, events)

    aisix_path = "secrets/aisix.env"
    os.makedirs("secrets", exist_ok=True)
    with open(aisix_path, "w") as f:
        f.write(f"INFISICAL_CLIENT_ID=\n")
        f.write(f"INFISICAL_CLIENT_SECRET=\n")
        f.write(f"INFISICAL_PROJECT_ID={project_id}\n")
        f.write(f"INFISICAL_API_URL=http://infisical-backend:8080/api\n")
        f.write(f"INFISICAL_ENV={env_slug}\n")
    print(f"\nSaved credentials to {aisix_path}")
    print(f"\nNext:")
    print(f"  1. Create Machine Identity for AISIX, add INFISICAL_CLIENT_ID and INFISICAL_CLIENT_SECRET to secrets/aisix.env")
    print(f"  2. Copy secrets/aisix.env to all clusters")
    print(f"  3. Add AIPROVIDER__ secrets to /aisix_ai_providers and API keys to /aisix_keys")
    print(f"  4. Start/restart AISIX in clusters")


if __name__ == "__main__":
    main()
