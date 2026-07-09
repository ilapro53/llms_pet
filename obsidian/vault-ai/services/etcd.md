# etcd

Distributed key-value store. Stores AISIX configuration (providers, models, API keys, rate limits, guardrails).

- Image: `quay.io/coreos/etcd:v3.5.15`
- Port: `:2379`
- Data: `./data/etcd/data/` (bind mount)
- Single-node cluster

## Important Notes
- etcd does NOT encrypt data at rest. `EncryptionConfiguration` from K8s docs does not apply to etcd itself.
- For production, use LUKS/dm-crypt on the host volume.
- AISIX connects to etcd on startup and watches for config changes.
