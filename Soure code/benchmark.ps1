$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
function Check-Exit { if ($LASTEXITCODE -ne 0) { throw 'Benchmark failed. Other Spark jobs must not run concurrently.' } }
docker compose up -d --no-build namenode datanode1 datanode2 datanode3 spark-master spark-client spark-worker1
Check-Exit
try {
    # Order 2,1,3 reduces the advantage of always testing more workers last.
    foreach ($workerCount in @(2,1,3)) {
        docker compose --profile benchmark stop spark-worker2 spark-worker3
        Check-Exit
        if ($workerCount -ge 2) { docker compose up -d --no-build spark-worker2; Check-Exit }
        if ($workerCount -eq 3) { docker compose --profile benchmark up -d --no-build spark-worker3; Check-Exit }
        docker compose exec -T spark-client python3 /app/jobs/wait_workers.py $workerCount
        Check-Exit
        docker compose exec -T spark-client /opt/spark/bin/spark-submit --master spark://spark-master:7077 --conf spark.driver.host=spark-client --conf spark.driver.bindAddress=0.0.0.0 --executor-memory 1g --total-executor-cores $workerCount /app/jobs/benchmark_scaling.py --workers $workerCount --factor 10
        Check-Exit
    }
} finally {
    docker compose --profile benchmark stop spark-worker3
    docker compose up -d --no-build spark-worker2
}
docker compose exec -T spark-client python3 /app/jobs/summarize_benchmark.py
Check-Exit
