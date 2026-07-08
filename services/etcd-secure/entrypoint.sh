#!/bin/bash
set -e

CIPHER_DIR=/var/lib/etcd-cipher
PLAIN_DIR=/var/lib/etcd
KEY_FILE=/etc/etcd/key
GOCRYPT_CONF="$CIPHER_DIR/gocryptfs.conf"

mkdir -p "$CIPHER_DIR" "$PLAIN_DIR" "$(dirname "$KEY_FILE")"

# Generate key on first run
if [ ! -f "$KEY_FILE" ]; then
    echo "[etcd-secure] generating new encryption key"
    head -c 32 /dev/urandom | base64 > "$KEY_FILE"
    chmod 600 "$KEY_FILE"
fi

# Initialize cipher dir if first run
if [ ! -f "$GOCRYPT_CONF" ]; then
    echo "[etcd-secure] initializing encrypted filesystem"
    gocryptfs -passfile "$KEY_FILE" -init "$CIPHER_DIR"
fi

# Mount gocryptfs: cipher dir encrypted, plain view at PLAIN_DIR
gocryptfs -passfile "$KEY_FILE" -nosyslog -fg "$CIPHER_DIR" "$PLAIN_DIR" &
GOCRYPT_PID=$!
sleep 1

trap "kill $GOCRYPT_PID 2>/dev/null || true" EXIT

exec etcd \
    --name default \
    --initial-cluster default=http://localhost:2380 \
    --initial-advertise-peer-urls http://0.0.0.0:2380 \
    --initial-cluster-state new \
    --advertise-client-urls http://etcd:2379 \
    --listen-client-urls http://0.0.0.0:2379 \
    --data-dir "$PLAIN_DIR"
