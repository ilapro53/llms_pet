import json, urllib.request
r = urllib.request.Request("http://localhost:3001/admin/v1/apikeys", headers={"Authorization":"Bearer admin-local-change-me"})
for k in json.loads(urllib.request.urlopen(r).read()):
    v = k["value"]
    print(f"  hash={v['key_hash'][:16]}.. models={v['allowed_models']}")
