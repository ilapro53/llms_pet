# Proxies

## nginx Load Balancer (`configs/nginx-lb.conf`)
```
:4000 → nginx
         ├── aisix:3000  (primary)
         └── aisix-2:3000  (backup — only when primary is down)
```
- Round-robin without active health checks
- `max_fails=1 fail_timeout=300s` — after 1 failure, exclude for 5 min
- Dynamic DNS resolution via Docker DNS (`resolver 127.0.0.11`)
- Response header `X-Upstream` shows which upstream served

## Bifrost (alternative)
- Standalone AI gateway on `:8080`, conflicts with AISIX on features
- Useful for comparison/testing different gateway approaches
- Has Web UI for configuration
