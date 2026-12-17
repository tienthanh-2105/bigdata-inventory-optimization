import csv
from pathlib import Path
from pyspark.sql import SparkSession,functions as F

s=(SparkSession.builder.appName('Detai6-Inventory-Inputs').config('spark.hadoop.fs.defaultFS','hdfs://namenode:8020').getOrCreate())
s.sparkContext.setLogLevel('WARN')
try:
    p=Path('/app/output')
    panel=s.read.parquet('hdfs://namenode:8020/detai6/features/weekly_panel')
    for name,df in [('inventory_history.csv',panel.select('StockCode','Week','Demand','OriginalSales','HistoricalPrice')),
                    ('country_sales.csv',s.read.parquet('hdfs://namenode:8020/detai6/clean/transactions').groupBy('Country').agg(F.sum('RevenueOriginal').cast('double').alias('SalesGBP')))]:
        with (p/name).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=df.columns);w.writeheader();w.writerows([r.asDict() for r in df.collect()])
    print('INVENTORY_INPUTS_EXPORTED',flush=True)
finally:s.stop()
