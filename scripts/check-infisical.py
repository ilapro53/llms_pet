import json, urllib.request, urllib.error

cid = "f6a047d0-8f0b-4295-aefa-15a08f738c69"
csec = "26f820a88bf56adb0684ce8be27f5d46643f43780220a20d4f3b0e538766a2a8"
ws = "a43793ec-c37a-4e30-b32c-6ef8bfe0bf43"

body = json.dumps({"clientId": cid, "clientSecret": csec}).encode()
req = urllib.request.Request("http://localhost:8081/api/v1/auth/universal-auth/login", data=body, headers={"Content-Type":"application/json"})
token = json.loads(urllib.request.urlopen(req).read())["accessToken"]
hdr = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}

# Try with environment ID instead of slug
env_id = "cc471606-c7bf-4964-9159-ba8a286031d2"
urls = [
    f"http://localhost:8081/api/v3/secrets?environment={env_id}&workspaceId={ws}",
    f"http://localhost:8081/api/v3/secrets?environmentSlug=dev&workspaceId={ws}",
    f"http://localhost:8081/api/v3/secrets?envSlug=dev&workspaceId={ws}",
]

for url in urls:
    try:
        req = urllib.request.Request(url, headers=hdr)
        data = json.loads(urllib.request.urlopen(req).read())
        secs = data.get("secrets", [])
        print(f"OK ({url[-30:]}): {len(secs)} secrets")
        if secs:
            s = secs[0]
            print(f"  Keys: {list(s.keys())}")
            print(f"  Name: {s.get('secretKey', s.get('key', '?'))}")
    except urllib.error.HTTPError as e:
        print(f"ERR {e.code}: {e.read().decode()[:100]}")
