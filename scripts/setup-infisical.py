#!/usr/bin/env python3
"""Generate Infisical secrets file.

Interactive mode (default):
  python3 scripts/setup-infisical.py

Non-interactive mode:
  python3 scripts/setup-infisical.py --create
  python3 scripts/setup-infisical.py -c -e <key> -a <secret>
"""

import os
import sys
import secrets
import base64
import argparse
from getpass import getpass

path = "configs/infisical.secrets.env"


def gen_hex(n=16):
    return secrets.token_hex(n)


def gen_b64(n=32):
    return base64.b64encode(secrets.token_bytes(n)).decode()


def gen_token(n=16):
    return secrets.token_urlsafe(n)


def ask(prompt, default, hidden=False):
    if default:
        prompt = f"{prompt} [{default}]: "
    else:
        prompt = f"{prompt}: "
    if hidden:
        val = getpass(prompt)
    else:
        val = input(prompt)
    return val.strip() or default


def main():
    parser = argparse.ArgumentParser(description="Generate Infisical secrets file")
    parser.add_argument("-e", "--encryption-key", help="ENCRYPTION_KEY (default: random hex)")
    parser.add_argument("-a", "--auth-secret", help="AUTH_SECRET (default: random base64)")
    parser.add_argument("-u", "--pg-user", help='POSTGRES_USER (default: "infisical")')
    parser.add_argument("-p", "--pg-password", help="POSTGRES_PASSWORD (default: random)")
    parser.add_argument("-c", "--create", action="store_true", help="Create the secrets file (non-interactive)")
    args = parser.parse_args()

    if args.create:
        # Non‑interactive mode
        if os.path.exists(path):
            print(f"{path} already exists — not overwriting")
            return
        enc_key = args.encryption_key or gen_hex()
        auth_secret = args.auth_secret or gen_b64()
        pg_user = args.pg_user or "infisical"
        pg_pass = args.pg_password or gen_token()
    else:
        # Interactive mode
        enc_key = ask("ENCRYPTION_KEY", args.encryption_key or gen_hex())
        auth_secret = ask("AUTH_SECRET", args.auth_secret or gen_b64())
        pg_user = ask("POSTGRES_USER", args.pg_user or "infisical")
        pg_pass = ask("POSTGRES_PASSWORD", args.pg_password or gen_token(), hidden=True)

        if os.path.exists(path):
            yn = input(f"{path} exists. Overwrite? (y/N): ").strip().lower()
            if yn != "y":
                print("Canceled")
                return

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
    if not args.create or not args.encryption_key:
        print(f"ENCRYPTION_KEY: {enc_key}")
    if not args.create or not args.auth_secret:
        print(f"AUTH_SECRET:    {auth_secret}")
    if not args.create or not args.pg_password:
        print(f"PG_PASSWORD:    {pg_pass}")
    print("Back up these keys. Losing them == losing access to secrets.")


if __name__ == "__main__":
    main()
