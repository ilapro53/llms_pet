# Generates Infisical secrets file (gitignored).
# Config is in configs/infisical.conf (committed).

$ErrorActionPreference = "Stop"

Write-Host "Generating Infisical encryption keys..." -ForegroundColor Cyan

$encKey = python3 -c "import secrets; print(secrets.token_hex(16))"
$authSecret = python3 -c "import secrets, base64; print(base64.b64encode(secrets.token_bytes(32)).decode())"

$envContent = @"
# Infisical secrets — DO NOT COMMIT
ENCRYPTION_KEY=$encKey
AUTH_SECRET=$authSecret
POSTGRES_USER=infisical
POSTGRES_PASSWORD=infisical
DB_CONNECTION_URI=postgres://infisical:infisical@infisical-db:5432/infisical
"@

Set-Content "configs/infisical.secrets.env" -Value $envContent -Encoding ASCII

Write-Host "Created configs/infisical.secrets.env" -ForegroundColor Green
Write-Host "Encryption key: $encKey" -ForegroundColor Yellow
Write-Host "Auth secret:    $authSecret" -ForegroundColor Yellow
Write-Host "Back up these keys. Losing them == losing access to secrets."
