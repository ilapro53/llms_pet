#!/usr/bin/env python3
"""Generate Infisical secrets file if not exists.

Creates configs/infisical.secrets.env with random ENCRYPTION_KEY and
AUTH_SECRET. Does NOT overwrite if file already exists.

Usage:
  python3 scripts/setup-infisical.py
"""

import os
import secrets
import base64

path = "configs/infisical.secrets.env"

if os.path.exists(path):
    print(f"{path} already exists — not overwriting")
    raise SystemExit(0)

enc_key = secrets.token_hex(16)
auth_secret = base64.b64encode(secrets.token_bytes(32)).decode()

content = f"""# Infisical secrets — DO NOT COMMIT
ENCRYPTION_KEY={enc_key}
AUTH_SECRET={auth_secret}
POSTGRES_USER=infisical
POSTGRES_PASSWORD=infisical
DB_CONNECTION_URI=postgres://infisical:infisical@infisical-db:5432/infisical
"""

with open(path, "w") as f:
    f.write(content)

print(f"Created {path}")
print(f"Encryption key: {enc_key}")
print(f"Auth secret:    {auth_secret}")
print("Back up these keys. Losing them == losing access to secrets.")
