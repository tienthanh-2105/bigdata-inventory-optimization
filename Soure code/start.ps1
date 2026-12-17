$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
New-Item -ItemType Directory -Path 'output' -Force | Out-Null
docker compose up -d
if ($LASTEXITCODE -ne 0) { throw 'Khong khoi dong duoc cum Docker.' }
