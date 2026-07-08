#!/usr/bin/env python3
"""Generate Infisical secrets file.

If a value flag is omitted, a random one is generated.

Usage:
  python3 scripts/setup-infisical.py --create
  python3 scripts/setup-infisical.py -c -e <key> -a <secret>
"""

import os
import sys
import secrets
import base64
import argparse

path = "configs/infisical.secrets.env"


def gen_hex(n=16):
    return secrets.token_hex(n)


def gen_b64(n=32):
    return base64.b64encode(secrets.token_bytes(n)).decode()


def gen_token(n=16):
    return secrets.token_urlsafe(n)


def main():
    parser = argparse.ArgumentParser(description="Generate Infisical secrets file")
    parser.add_argument("-e", "--encryption-key", help="ENCRYPTION_KEY (default: random hex)")
    parser.add_argument("-a", "--auth-secret", help="AUTH_SECRET (default: random base64)")
    parser.add_argument("-u", "--pg-user", help="POSTGRES_USER (\"default: infisical\")")
    parser.add_argument("-p", "--pg-password", help="POSTGRES_PASSWORD (default: random)")
    parser.add_argument("-c", "--create", action="store_true", help="Create the secrets file")
    args = parser.parse_args()

    if not args.create:
        parser.print_help()
        print()
        print("Use --create to write the file.")
        return

    if os.path.exists(path):
        print(f"{path} already exists — not overwriting")
        return

    enc_key = args.encryption_key or gen_hex()
    auth_secret = args.auth_secret or gen_b64()
    pg_user = args.pg_user or "infisical"
    pg_pass = args.pg_password or gen_token()

    content = f"""# Infisical secrets — DO NOT COMMIT
ENCRYPTION_KEY={enc_key}
AUTH_SECRET={auth_secret}
POSTGRES_USER={pg_user}
POSTGRES_PASSWORD={pg_pass}
DB_CONNECTION_URI=postgres://{pg_user}:{pg_pass}@infisical-db:5432/infisical
"""

    with open(path, "w") as f:
        f.write(content)

    print(f"Created {path}")
    if not args.encryption_key:
        print(f"ENCRYPTION_KEY: {enc_key}")
    if not args.auth_secret:
        print(f"AUTH_SECRET:    {auth_secret}")
    if not args.pg_password:
        print(f"PG_PASSWORD:    {pg_pass}")
    print("Back up these keys. Losing them == losing access to secrets.")


if __name__ == "__main__":
    main()
