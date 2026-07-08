#!/usr/bin/env python3
"""Generate Infisical secrets file if not exists.

Creates configs/infisical.secrets.env with random keys.
Does NOT overwrite if file already exists.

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
pg_pass = secrets.token_urlsafe(16)

content = f"""# Infisical secrets — DO NOT COMMIT
ENCRYPTION_KEY={enc_key}
AUTH_SECRET={auth_secret}
POSTGRES_USER=infisical
POSTGRES_PASSWORD={pg_pass}
DB_CONNECTION_URI=postgres://infisical:{pg_pass}@infisical-db:5432/infisical
"""

with open(path, "w") as f:
    f.write(content)

print(f"Created {path}")
print(f"Encryption key: {enc_key}")
print(f"Auth secret:    {auth_secret}")
print(f"PG password:    {pg_pass}")
print("Back up these keys. Losing them == losing access to secrets.")
