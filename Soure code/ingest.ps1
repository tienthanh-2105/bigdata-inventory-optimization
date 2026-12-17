$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
docker compose exec -T spark-client /opt/spark/bin/spark-submit --master spark://spark-master:7077 --conf spark.driver.host=spark-client --conf spark.driver.bindAddress=0.0.0.0 --executor-memory 1g --total-executor-cores 2 /app/jobs/ingest.py @args
if ($LASTEXITCODE -ne 0) { throw 'Nap du lieu that bai. Kiem tra log truoc khi chay lai.' }
