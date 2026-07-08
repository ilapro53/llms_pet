import json, urllib.request, urllib.error

ADMIN_TOKEN = ""  # leave empty, we'll create via the auth we have
INFISICAL_URL = "http://localhost:8081/api"
WS = "a43793ec-c37a-4e30-b32c-6ef8bfe0bf43"
ENV_SLUG = "dev"

# Auth via machine identity
cid = "f6a047d0-8f0b-4295-aefa-15a08f738c69"
csec = "26f820a88bf56adb0684ce8be27f5d46643f43780220a20d4f3b0e538766a2a8"

body = json.dumps({"clientId": cid, "clientSecret": csec}).encode()
r = urllib.request.Request(f"{INFISICAL_URL}/v1/auth/universal-auth/login", data=body, headers={"Content-Type":"application/json"})
token = json.loads(urllib.request.urlopen(r).read())["accessToken"]
hdr = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

secrets = {
    "AIPROVIDER__OPENCODE_GO_API_BASE": "https://opencode.ai/zen/go/v1/",
    "AIPROVIDER__OPENCODE_GO_API_KEY": "sk-MWXZhXd2EjBK6DWhf9UyjGBBqTdLZWRbgqDDOIIHatz4tEzgsezQxWGnwMbZ5T6Z",
    "AIPROVIDER__OPENCODE_GO_ADAPTER": "openai",
    "AIPROVIDER__OPENCODE_GO_MODELS": "deepseek-v4-flash,minimax-m3,qwen3.7-max",
}

for key, value in secrets.items():
    payload = {
        "workspaceId": WS,
        "environment": ENV_SLUG,
        "secretKey": key,
        "secretValue": value,
        "type": "shared",
    }
    data = json.dumps(payload).encode()
    req = urllib.request.Request(f"{INFISICAL_URL}/v3/secrets/{key}?workspaceId={WS}&environment={ENV_SLUG}&type=shared",
                                 data=data, headers=hdr, method="PATCH")
    try:
        resp = urllib.request.urlopen(req).read()
        print(f"Created/Updated: {key}")
    except urllib.error.HTTPError as e:
        # Try POST if PATCH not supported
        if e.code == 404:
            req = urllib.request.Request(f"{INFISICAL_URL}/v3/secrets?workspaceId={WS}&environment={ENV_SLUG}",
                                         data=data, headers=hdr, method="POST")
            try:
                resp = urllib.request.urlopen(req).read()
                print(f"Created: {key}")
            except urllib.error.HTTPError as e2:
                print(f"FAIL {key}: {e2.code} {e2.read().decode()[:200]}")
        else:
            print(f"FAIL {key}: {e.code} {e.read().decode()[:200]}")
