$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
docker compose --profile dashboard up -d --no-build
if ($LASTEXITCODE -ne 0) { throw 'Hay mo Docker Desktop, cho Engine running roi chay lai.' }
Write-Output 'Dashboard http://localhost:8501'
Write-Output 'HDFS http://localhost:9870'
Write-Output 'Spark http://localhost:8080'
