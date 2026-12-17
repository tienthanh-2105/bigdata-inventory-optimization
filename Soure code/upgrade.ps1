$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
function Check-Exit { if ($LASTEXITCODE -ne 0) { throw 'Lenh nang cap that bai, xem log truoc khi chay tiep.' } }
docker compose up -d --no-build
Check-Exit
docker compose exec -T spark-client /opt/spark/bin/spark-submit --master spark://spark-master:7077 --conf spark.driver.host=spark-client --conf spark.driver.bindAddress=0.0.0.0 --executor-memory 1g --total-executor-cores 2 /app/jobs/upgrade_forecasts.py
Check-Exit
docker compose exec -T spark-client python3 /app/jobs/upgrade_policy.py
Check-Exit
docker compose exec -T spark-client python3 /app/jobs/verify_upgrade.py
Check-Exit
docker compose exec -T spark-client python3 /app/jobs/deploy_upgrade.py
Check-Exit
docker compose exec -T spark-client /opt/spark/bin/spark-submit --master spark://spark-master:7077 --conf spark.driver.host=spark-client --conf spark.driver.bindAddress=0.0.0.0 --executor-memory 1g --total-executor-cores 2 /app/jobs/publish_inventory.py
Check-Exit
docker compose --profile dashboard stop dashboard
docker compose --profile dashboard run --rm --no-deps dashboard python3 /app/jobs/serve_database.py
Check-Exit
docker compose --profile dashboard up -d --no-build dashboard
Check-Exit
docker compose --profile dashboard exec -T dashboard python3 /app/jobs/test_upgrade_dashboard.py
Check-Exit
Write-Output 'Nang cap hoan tat. Dashboard: http://localhost:8501'
