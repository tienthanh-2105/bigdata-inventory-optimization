"""Compute-only strong scaling on synthetic warehouses. No training data mutation."""
import argparse,json,time,urllib.request
from pathlib import Path
from pyspark.sql import SparkSession,functions as F

a=argparse.ArgumentParser();a.add_argument('--workers',type=int,required=True);a.add_argument('--factor',type=int,default=10);args=a.parse_args()
s=(SparkSession.builder.appName(f'Detai6-Benchmark-{args.workers}workers-{args.factor}x')
   .config('spark.hadoop.fs.defaultFS','hdfs://namenode:8020').config('spark.sql.shuffle.partitions','12')
   .config('spark.sql.adaptive.enabled','false').getOrCreate());s.sparkContext.setLogLevel('WARN')
try:
    alive=json.load(urllib.request.urlopen('http://spark-master:8080/json/',timeout=10))['aliveworkers']
    assert alive==args.workers,(alive,args.workers)
    source=s.read.parquet('hdfs://namenode:8020/detai6/clean/transactions').select('StockCode','QuantityOriginal','UnitPrice','Year','Month')
    reference=source.agg(F.count('*').alias('n'),F.sum('QuantityOriginal').alias('units')).first()
    def task(factor):
        expanded=source.crossJoin(F.broadcast(s.range(factor).select(F.col('id').alias('WarehouseID'))))
        agg=expanded.groupBy('WarehouseID','StockCode','Year','Month').agg(F.sum('QuantityOriginal').alias('Units'),F.sum(F.col('QuantityOriginal')*F.col('UnitPrice')).alias('Sales'))
        return agg.agg(F.count('*').alias('groups'),F.sum('Units').alias('units'),F.sum('Sales').cast('string').alias('sales')).first()
    task(1) # Untimed warm-up, including executor startup and source scan.
    times=[];checks=[]
    for repeat in range(3):
        start=time.perf_counter();value=task(args.factor);elapsed=time.perf_counter()-start
        assert value.units==reference.units*args.factor
        times.append(elapsed);checks.append(value.asDict())
        print('BENCHMARK_REPEAT',args.workers,repeat+1,round(elapsed,3),flush=True)
    result={'workers':args.workers,'factor':args.factor,'logical_rows':reference.n*args.factor,
            'timed_seconds':times,'checksums':checks,'warmup':'one untimed 1x aggregation',
            'scope':'ETL aggregate only; excludes Spark startup, not RF training; same physical Docker host'}
    p=Path('/app/output/upgrade');p.mkdir(exist_ok=True)
    (p/f'benchmark_{args.workers}workers.json').write_text(json.dumps(result,indent=2))
finally:s.stop()
