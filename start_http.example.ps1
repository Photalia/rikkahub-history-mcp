$ErrorActionPreference = "Stop"

# Copy this file to start_http.ps1 and replace the placeholders locally.
# Leave the Web password empty only when RikkaHub Web JWT is disabled.
$env:RIKKAHUB_WEB_PASSWORD = ""
$env:RIKKAHUB_WEB_PORT = "8080"
$env:RIKKAHUB_LAST_IP_FILE = "$PSScriptRoot\state\last_phone_ip.txt"

$env:RIKKAHUB_HISTORY_RUN_MODE = "http"
# 127.0.0.1 is the secure default. Use 0.0.0.0 only for trusted-LAN access.
$env:RIKKAHUB_HISTORY_HOST = "127.0.0.1"
$env:RIKKAHUB_HISTORY_PORT = "8766"
# Generate with: python -c "import secrets; print(secrets.token_urlsafe(32))"
$env:RIKKAHUB_HISTORY_TOKEN = "replace-with-a-long-random-token"

# Add the exact LAN hostname/IP and port used in RikkaHub's MCP URL.
$env:RIKKAHUB_HISTORY_ALLOWED_HOSTS = "192.168.0.10:8766"
$env:RIKKAHUB_HISTORY_ALLOWED_ORIGINS = "http://192.168.0.10:8766"

Set-Location $PSScriptRoot
& "$PSScriptRoot\.venv\Scripts\python.exe" -m rikkahub_history_mcp.server
