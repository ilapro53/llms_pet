import json, urllib.request, os, hashlib

cid = os.environ["INFISICAL_CLIENT_ID"]
csec = os.environ["INFISICAL_CLIENT_SECRET"]
ws = os.environ["INFISICAL_PROJECT_ID"]
api = os.environ.get("INFISICAL_API_URL", "http://infisical-backend:8080/api")

body = json.dumps({"clientId": cid, "clientSecret": csec}).encode()
r = urllib.request.Request(api + "/v1/auth/universal-auth/login", data=body, headers={"Content-Type":"application/json"})
token = json.loads(urllib.request.urlopen(r).read())["accessToken"]
hdr = {"Authorization": "Bearer " + token}

url = f"{api}/v4/secrets?environment=dev&projectId={ws}&secretPath=/aisix_keys"
r2 = urllib.request.Request(url, headers=hdr)
for s in json.loads(urllib.request.urlopen(r2).read()).get("secrets", []):
    kh = hashlib.sha256(s["secretValue"].encode()).hexdigest()[:16]
    print(f"  {s['secretKey']} = {s['secretValue'][:20]} hash={kh}")
