$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
docker compose exec -T spark-client /opt/spark/bin/spark-submit --master spark://spark-master:7077 --conf spark.driver.host=spark-client --conf spark.driver.bindAddress=0.0.0.0 --executor-memory 1g --total-executor-cores 2 /app/jobs/train_forecast.py
if ($LASTEXITCODE -ne 0) { throw 'Forecast pipeline failed' }
docker compose exec -T spark-client python3 /app/jobs/summarize_forecast.py
