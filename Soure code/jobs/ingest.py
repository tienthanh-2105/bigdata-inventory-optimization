"""Step 2: distributed CSV -> HDFS Parquet; verify readback counts and types."""
import argparse
import json
from pathlib import Path
from pyspark.sql import SparkSession, functions as F, types as T

parser = argparse.ArgumentParser()
parser.add_argument('--overwrite', action='store_true')
args = parser.parse_args()
spark = (SparkSession.builder.appName('Detai6-Step2-CSV-to-HDFS')
         .config('spark.hadoop.fs.defaultFS', 'hdfs://namenode:8020')
         .config('spark.hadoop.dfs.replication', '2')
         .config('spark.hadoop.dfs.blocksize', '16777216')
         .config('spark.sql.shuffle.partitions', '6').getOrCreate())
spark.sparkContext.setLogLevel('WARN')
base = 'hdfs://namenode:8020/detai6'
mode = 'overwrite' if args.overwrite else 'errorifexists'
fields = ['InvoiceNo','StockCode','Description','Quantity','InvoiceDate','UnitPrice',
          'CustomerID','Country','SourceSheet','SourceRow']
extra = ['QuantityOriginal','RevenueOriginal','Revenue','WasWinsorized']

def csv_input(name, columns):
    schema = T.StructType([T.StructField(c, T.StringType(), True) for c in columns])
    return (spark.read.schema(schema).option('header', True).option('multiLine', True)
            .option('escape', '"').option('mode', 'FAILFAST').csv('file:///input/' + name))

try:
    expected = json.loads(Path('/input/ket_qua_xu_ly.json').read_text(encoding='utf-8'))
    raw = csv_input('01_giao_dich_chuan_hoa.csv', fields)
    n_raw = raw.count()
    assert n_raw == expected['raw_rows'], (n_raw, expected['raw_rows'])
    raw.repartition(6).write.mode(mode).option('compression','snappy').parquet(base+'/raw/transactions')
    clean = csv_input('02_giao_dich_sach.csv', fields+extra)
    for c in ('Quantity','QuantityOriginal','SourceRow'):
        clean = clean.withColumn(c, F.col(c).cast('long'))
    for c in ('UnitPrice','Revenue','RevenueOriginal'):
        clean = clean.withColumn(c, F.col(c).cast('decimal(24,6)'))
    clean = (clean.withColumn('InvoiceDate', F.to_timestamp('InvoiceDate','yyyy-MM-dd HH:mm:ss'))
             .withColumn('WasWinsorized', F.col('WasWinsorized').cast('int'))
             .withColumn('Year', F.year('InvoiceDate')).withColumn('Month',F.month('InvoiceDate')))
    clean.repartition(6).write.mode(mode).option('compression','snappy').partitionBy('Year','Month').parquet(base+'/clean/transactions')
    back_raw = spark.read.parquet(base+'/raw/transactions')
    back_clean = spark.read.parquet(base+'/clean/transactions')
    n_clean = back_clean.count()
    assert back_raw.count() == n_raw
    assert n_clean == expected['clean_rows']
    invalid = back_clean.filter(F.col('Quantity').isNull() | (F.col('Quantity')<=0) |
                               F.col('UnitPrice').isNull() | (F.col('UnitPrice')<=0) |
                               F.col('InvoiceDate').isNull()).count()
    assert invalid == 0, invalid
    group = back_clean.groupBy('Country').agg(F.count('*').alias('Transactions')).orderBy(F.desc('Transactions'))
    group.show(5, truncate=False)
    back_clean.printSchema()
    back_clean.select('InvoiceNo','StockCode','Quantity','InvoiceDate','UnitPrice').show(5, truncate=False)
    result = {'status':'passed', 'spark_version':spark.version, 'spark_master':spark.sparkContext.master,
              'application_id':spark.sparkContext.applicationId,
              'raw_rows':n_raw,'clean_rows':n_clean,'invalid_clean_rows':invalid,
              'raw_path':base+'/raw/transactions','clean_path':base+'/clean/transactions',
              'clean_skus':back_clean.select('StockCode').distinct().count(),
              'partitions':back_clean.select('Year','Month').distinct().count(),
              'top_countries':[r.asDict() for r in group.limit(5).collect()]}
    Path('/app/output/step2_result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('STEP2_SUCCESS',json.dumps(result),flush=True)
finally:
    spark.stop()
