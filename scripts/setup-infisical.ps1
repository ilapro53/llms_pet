# Generates Infisical encryption keys and creates .env.infisical

$ErrorActionPreference = "Stop"

Write-Host "Generating Infisical encryption keys..." -ForegroundColor Cyan

$encKey = python3 -c "import secrets; print(secrets.token_hex(16))"
$authSecret = python3 -c "import secrets, base64; print(base64.b64encode(secrets.token_bytes(32)).decode())"

$envContent = @"
# === INFISICAL ===
NODE_ENV=production

# DNS / domain (not used locally)
SITE_URL=http://localhost:8081

# Encryption (generate once, save securely)
ENCRYPTION_KEY=$encKey
AUTH_SECRET=$authSecret

# PostgreSQL
DB_CONNECTION_URI=postgres://infisical:infisical@infisical-db:5432/infisical
POSTGRES_HOST=infisical-db
POSTGRES_PORT=5432
POSTGRES_USER=infisical
POSTGRES_PASSWORD=infisical
POSTGRES_DB=infisical

# Redis
REDIS_URL=redis://infisical-redis:6379

# Admin
# (set SMTP to enable user invites)
"@

Set-Content "configs/.env.infisical" -Value $envContent -Encoding ASCII

Write-Host "Created configs/.env.infisical" -ForegroundColor Green
Write-Host "Encryption key: $encKey" -ForegroundColor Yellow
Write-Host "Auth secret:    $authSecret" -ForegroundColor Yellow
Write-Host "Back up these keys. Losing them == losing access to secrets."
