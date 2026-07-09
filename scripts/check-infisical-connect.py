import os, urllib.request, json

url = os.environ.get("INFISICAL_API_URL", "http://infisical-backend:8080/api") + "/v1/auth/universal-auth/login"
print("URL:", url)

body = json.dumps({
    "clientId": "f6a047d0-8f0b-4295-aefa-15a08f738c69",
    "clientSecret": "26f820a88bf56adb0684ce8be27f5d46643f43780220a20d4f3b0e538766a2a8"
}).encode()

try:
    r = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    resp = urllib.request.urlopen(r, timeout=10)
    print("Status:", resp.status)
    data = json.loads(resp.read())
    print("Token:", data["accessToken"][:30])
except Exception as e:
    print("Error:", type(e).__name__, e)
