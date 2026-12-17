$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (Test-Path 'output\upgrade\verification.json') {
    & "$PSScriptRoot\upgrade.ps1"
    exit $LASTEXITCODE
}
function Check-Exit { if ($LASTEXITCODE -ne 0) { throw 'Lenh vua chay that bai. Xem log truoc khi tiep tuc.' } }
docker compose up -d --no-build
Check-Exit
# Reuse the Step 3/4 model output. Refresh only inventory inputs and outputs.
docker compose exec -T spark-client /opt/spark/bin/spark-submit --master spark://spark-master:7077 --conf spark.driver.host=spark-client --conf spark.driver.bindAddress=0.0.0.0 --executor-memory 1g --total-executor-cores 2 /app/jobs/export_inventory_inputs.py
Check-Exit
docker compose exec -T spark-client python3 /app/jobs/build_inventory.py
Check-Exit
docker compose exec -T spark-client python3 /app/jobs/verify_inventory.py
Check-Exit
docker compose exec -T spark-client /opt/spark/bin/spark-submit --master spark://spark-master:7077 --conf spark.driver.host=spark-client --conf spark.driver.bindAddress=0.0.0.0 --executor-memory 1g --total-executor-cores 2 /app/jobs/publish_inventory.py
Check-Exit
docker compose --profile dashboard run --rm --no-deps dashboard python3 /app/jobs/serve_database.py
Check-Exit
docker compose --profile dashboard up -d --no-build dashboard
Check-Exit
docker compose --profile dashboard exec -T dashboard python3 /app/jobs/test_dashboard.py
Check-Exit
Write-Output 'Dashboard: http://localhost:8501'
