"""Read persisted HDFS data from a new Spark job (no writes to HDFS)."""
import json
from pathlib import Path
from pyspark.sql import SparkSession, functions as F

spark = (SparkSession.builder.appName('Detai6-Step2-Persistence-Check')
         .config('spark.hadoop.fs.defaultFS','hdfs://namenode:8020').getOrCreate())
spark.sparkContext.setLogLevel('WARN')
try:
    previous = json.loads(Path('/app/output/step2_result.json').read_text())
    raw = spark.read.parquet(previous['raw_path'])
    clean = spark.read.parquet(previous['clean_path'])
    counts = {'raw_rows':raw.count(), 'clean_rows':clean.count()}
    assert counts['raw_rows']==previous['raw_rows']
    assert counts['clean_rows']==previous['clean_rows']
    result = {'status':'passed',**counts,'new_application_id':spark.sparkContext.applicationId,
              'description':'Data read successfully after restarting NameNode and DataNodes.'}
    Path('/app/output/persistence_check.json').write_text(json.dumps(result,indent=2))
    print('PERSISTENCE_SUCCESS',json.dumps(result),flush=True)
finally:
    spark.stop()
