import json, urllib.request

data = json.dumps({"email": "ilapro53@gmail.com", "password": "123456789123456789", "organization": "AI Project"}).encode()
r = urllib.request.Request("http://localhost:8081/api/v1/admin/bootstrap", data=data, headers={"Content-Type":"application/json"})
try:
    resp = json.loads(urllib.request.urlopen(r, timeout=15).read())
    token = resp.get("identity", {}).get("credentials", {}).get("token", "?")
    print("OK")
    print("Token:", token[:40])
except urllib.error.HTTPError as e:
    err = json.loads(e.read())
    print(f"HTTP {e.code}: {err.get('message', err)}")
