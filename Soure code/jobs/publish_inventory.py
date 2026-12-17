from pyspark.sql import SparkSession,functions as F
s=(SparkSession.builder.appName('Detai6-Inventory-Gold').config('spark.hadoop.fs.defaultFS','hdfs://namenode:8020').config('spark.hadoop.dfs.replication','2').getOrCreate())
s.sparkContext.setLogLevel('WARN')
try:
    for table,filename in [('inventory_plan','inventory_plan.csv'),('simulation_weekly','simulation_weekly.csv'),('simulation_trace','simulation_trace.csv')]:
        df=s.read.option('header',True).csv('file:///app/output/'+filename)
        identifiers={'StockCode','ABCXYZ','PlanWeek','Warehouse_ID','Reason','AllocationReason','Week','Policy','AllocationMode'}
        for c in df.columns:
            if c not in identifiers:
                df=df.withColumn(c,F.col(c).cast('boolean' if c in {'Eligible','IsSimulated'} else 'double'))
        df.repartition(2).write.mode('overwrite').parquet('hdfs://namenode:8020/detai6/gold/'+table)
        n=s.read.parquet('hdfs://namenode:8020/detai6/gold/'+table).count()
        assert n=={'inventory_plan':300,'simulation_weekly':52,'simulation_trace':15600}[table]
        print('GOLD_VERIFIED',table,n,flush=True)
finally:s.stop()
