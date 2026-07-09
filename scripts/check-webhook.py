import json, urllib.request, os

cid = os.environ["INFISICAL_CLIENT_ID"]
csec = os.environ["INFISICAL_CLIENT_SECRET"]
ws = os.environ["INFISICAL_PROJECT_ID"]
api = "http://infisical-backend:8080/api"

body = json.dumps({"clientId": cid, "clientSecret": csec}).encode()
r = urllib.request.Request(api + "/v1/auth/universal-auth/login", data=body, headers={"Content-Type":"application/json"})
token = json.loads(urllib.request.urlopen(r).read())["accessToken"]
hdr = {"Authorization": "Bearer " + token}

r2 = urllib.request.Request(f"{api}/v1/webhooks?projectId={ws}", headers=hdr)
data = json.loads(urllib.request.urlopen(r2).read())
for w in data.get("webhooks", []):
    print(f"  path={w.get('secretPath','?')} url={w['url']} disabled={w.get('isDisabled',False)} last={w.get('lastStatus','never')}")
