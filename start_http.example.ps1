$ErrorActionPreference = "Stop"

# Copy this file to start_http.ps1 and replace the placeholders locally.
$env:RIKKAHUB_WEB_PASSWORD = "change-me"
$env:RIKKAHUB_WEB_PORT = "8080"
$env:RIKKAHUB_LAST_IP_FILE = "$PSScriptRoot\state\last_phone_ip.txt"

$env:RIKKAHUB_HISTORY_RUN_MODE = "http"
$env:RIKKAHUB_HISTORY_HOST = "0.0.0.0"
$env:RIKKAHUB_HISTORY_PORT = "8766"
$env:RIKKAHUB_HISTORY_TOKEN = "change-me-to-a-long-random-token"

# Allow the LAN hostname/IP that RikkaHub uses in its MCP URL.
$env:RIKKAHUB_HISTORY_ALLOWED_HOSTS = "192.168.0.10:8766"
$env:RIKKAHUB_HISTORY_ALLOWED_ORIGINS = "http://192.168.0.10:8766"

Set-Location $PSScriptRoot
& "$PSScriptRoot\.venv\Scripts\python.exe" -m rikkahub_history_mcp.server
