import json, urllib.request

for model in ["deepseek-v4-flash", "minimax-m3", "qwen3.7-max"]:
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": "Say hi in 1 word"}]}).encode()
    req = urllib.request.Request(
        "http://localhost:4000/v1/chat/completions",
        data=body,
        headers={"Authorization": "Bearer test-key", "Content-Type": "application/json"},
    )
    try:
        resp = urllib.request.urlopen(req, timeout=90)
        data = json.loads(resp.read())
        reply = data["choices"][0]["message"]["content"][:80]
        print(f"{model}: {reply}")
    except Exception as e:
        print(f"{model}: ERROR {e}")
