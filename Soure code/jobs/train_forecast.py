"""Steps 3/4: chronological panel, train-only preprocessing, global RF vs MA4."""
import csv
import json
from pathlib import Path
from datetime import timedelta
from pyspark.sql import SparkSession, Window, functions as F
from pyspark.ml.feature import VectorAssembler
from pyspark.ml.regression import RandomForestRegressor

OUT = Path('/app/output')
BASE = 'hdfs://namenode:8020/detai6'
TRAIN_END = '2011-03-07'
TEST_START = '2011-06-06'
spark = (SparkSession.builder.appName('Detai6-Steps3-4-Forecasting')
         .config('spark.hadoop.fs.defaultFS','hdfs://namenode:8020')
         .config('spark.hadoop.dfs.replication','2')
         .config('spark.sql.shuffle.partitions','6').getOrCreate())
spark.sparkContext.setLogLevel('WARN')

def export(name, df):
    rows = [r.asDict() for r in df.collect()]
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=df.columns); w.writeheader(); w.writerows(rows)

def metrics(df, prediction, label='Demand'):
    r=df.agg(F.sum(F.abs(F.col(prediction)-F.col(label))).alias('ae'),
             F.sum(label).alias('actual'),
             F.avg(F.pow(F.col(prediction)-F.col(label),2)).alias('mse'),
             F.count('*').alias('n')).first()
    return {'wape':float(r.ae/r.actual) if r.actual else None,
            'rmse':float(r.mse**.5),'rows':r.n}

try:
    sales=spark.read.parquet(BASE+'/clean/transactions').withColumn('Week',F.to_date(F.date_trunc('week','InvoiceDate')))
    bounds=sales.agg(F.min(F.to_date('InvoiceDate')).alias('lo'),F.max(F.to_date('InvoiceDate')).alias('hi')).first()
    # Drop boundary weeks that do not cover all 7 calendar days in source.
    first=bounds.lo+timedelta(days=(7-bounds.lo.weekday())%7)
    last=bounds.hi-timedelta(days=bounds.hi.weekday())
    if bounds.hi.weekday()!=6: last-=timedelta(days=7)
    sales=sales.filter((F.col('Week')>=F.lit(first))&(F.col('Week')<=F.lit(last)))
    history=sales.filter(F.col('Week')<TRAIN_END)
    sku_stats=history.groupBy('StockCode').agg(
        F.sum(F.col('QuantityOriginal')*F.col('UnitPrice')).alias('TrainingSalesValue'),
        F.countDistinct('Week').alias('ActiveTrainingWeeks'),F.min('Week').alias('FirstWeek'),
        (F.sum(F.col('QuantityOriginal')*F.col('UnitPrice'))/F.sum('QuantityOriginal')).cast('double').alias('HistoricalPrice'),
        F.percentile_approx('QuantityOriginal',.99,10000).alias('TrainingP99'))
    selected=sku_stats.filter(F.col('ActiveTrainingWeeks')>=26).orderBy(F.desc('TrainingSalesValue')).limit(300).cache()
    n_skus=selected.count()
    assert n_skus>0
    export('selected_skus.csv',selected)
    # Recover original positive quantities, then refit caps on train only.
    modeled=(sales.join(F.broadcast(selected),'StockCode')
             .withColumn('ModelQuantity',F.least('QuantityOriginal','TrainingP99')))
    weekly=modeled.groupBy('StockCode','Week').agg(F.sum('ModelQuantity').cast('double').alias('Demand'),
                                                F.sum('QuantityOriginal').cast('double').alias('OriginalSales'))
    calendar=spark.sql(f"SELECT explode(sequence(date'{first}',date'{last}',interval 7 days)) AS Week")
    panel=(selected.crossJoin(F.broadcast(calendar)).filter(F.col('Week')>=F.col('FirstWeek'))
           .join(weekly,['StockCode','Week'],'left').fillna({'Demand':0.,'OriginalSales':0.}))
    panel.write.mode('overwrite').parquet(BASE+'/features/weekly_panel')
    w=Window.partitionBy('StockCode').orderBy('Week')
    features=panel
    for lag in (1,2,4): features=features.withColumn(f'Lag{lag}',F.lag('Demand',lag).over(w))
    for size in (4,8):
        win=w.rowsBetween(-size,-1)
        features=(features.withColumn(f'Mean{size}',F.avg('Demand').over(win))
                  .withColumn(f'Std{size}',F.stddev_pop('Demand').over(win))
                  .withColumn(f'ActiveRatio{size}',F.avg((F.col('Demand')>0).cast('double')).over(win)))
    features=(features.withColumn('PastWeeks',F.count('*').over(w.rowsBetween(Window.unboundedPreceding,-1)))
              .withColumn('Month',F.month('Week').cast('double'))
              .withColumn('WeekOfYear',F.weekofyear('Week').cast('double'))
              .withColumn('PeakSeason',F.month('Week').isin(11,12).cast('double'))
              .withColumn('Baseline',F.col('Mean4')).filter(F.col('PastWeeks')>=8))
    cols=['Lag1','Lag2','Lag4','Mean4','Std4','ActiveRatio4','Mean8','Std8','ActiveRatio8',
          'Month','WeekOfYear','PeakSeason','HistoricalPrice']
    # Fixed train-only ABC/XYZ covariates. Recompute groups for inventory later.
    stats=panel.filter(F.col('Week')<TRAIN_END).groupBy('StockCode').agg(
        (F.stddev_pop('Demand')/F.avg('Demand')).alias('CV'),
        F.sum(F.col('Demand')*F.col('HistoricalPrice')).alias('Value'))
    total=stats.agg(F.sum('Value')).first()[0]
    rank=Window.orderBy(F.desc('Value'),'StockCode').rowsBetween(Window.unboundedPreceding,-1)
    stats=(stats.withColumn('ShareBefore',F.coalesce(F.sum('Value').over(rank),F.lit(0.))/F.lit(total))
           .withColumn('ABC',F.when(F.col('ShareBefore')<.8,0.).when(F.col('ShareBefore')<.95,1.).otherwise(2.))
           .withColumn('XYZ',F.when(F.col('CV')<=.5,0.).when(F.col('CV')<=1.,1.).otherwise(2.)))
    features=features.join(F.broadcast(stats.select('StockCode','ABC','XYZ')),'StockCode')
    cols+=['ABC','XYZ']
    features.write.mode('overwrite').parquet(BASE+'/features/training_table')
    assembler=VectorAssembler(inputCols=cols,outputCol='features')
    data=assembler.transform(features).cache()
    train=data.filter(F.col('Week')<TRAIN_END)
    val=data.filter((F.col('Week')>=TRAIN_END)&(F.col('Week')<TEST_START))
    test=data.filter(F.col('Week')>=TEST_START)
    counts={'train':train.count(),'validation':val.count(),'test':test.count()}
    assert min(counts.values())>0
    print('STEP3_SUCCESS',n_skus,counts,flush=True)
    rf=RandomForestRegressor(labelCol='Demand',predictionCol='RF',numTrees=40,maxDepth=6,
                             minInstancesPerNode=5,seed=42)
    model=rf.fit(train)
    model.write().overwrite().save(BASE+'/models/rf_evaluation')
    vp=model.transform(val).cache(); tp=model.transform(test).cache()
    scores={name:{'baseline':metrics(df,'Baseline'),'random_forest':metrics(df,'RF')}
            for name,df in [('validation',vp),('test',tp)]}
    selected_method='random_forest' if scores['validation']['random_forest']['wape']<scores['validation']['baseline']['wape'] else 'baseline'
    scores['test_original_sales']={key:metrics(tp,col,'OriginalSales') for key,col in [('baseline','Baseline'),('random_forest','RF')]}
    export('validation_predictions.csv',vp.select('StockCode','Week','Demand','OriginalSales','Baseline','RF'))
    export('test_predictions.csv',tp.select('StockCode','Week','Demand','OriginalSales','Baseline','RF'))
    pred_col='RF' if selected_method=='random_forest' else 'Baseline'
    errors=vp.groupBy('StockCode').agg(F.sqrt(F.avg(F.pow(F.col(pred_col)-F.col('Demand'),2))).alias('ValidationRMSE'))
    export('validation_errors_by_sku.csv',errors)
    export('feature_importance.csv',spark.createDataFrame([(c,float(v)) for c,v in zip(cols,model.featureImportances)],['Feature','Importance']).orderBy(F.desc('Importance')))
    tp.select('StockCode','Week','Demand','OriginalSales','Baseline','RF').write.mode('overwrite').parquet(BASE+'/gold/forecast_backtest')
    # Refit RF on all observed complete weeks for the next one-week forecast.
    final_model=rf.fit(data)
    final_model.write().overwrite().save(BASE+'/models/rf_final')
    nextweek=last+timedelta(days=7)
    next_rows=panel.filter(F.col('Week')==F.lit(last)).withColumn('Week',F.lit(nextweek)).withColumn('Demand',F.lit(0.)).withColumn('OriginalSales',F.lit(0.))
    extended=panel.unionByName(next_rows)
    nxt=extended
    for lag in (1,2,4):nxt=nxt.withColumn(f'Lag{lag}',F.lag('Demand',lag).over(w))
    for size in (4,8):
        win=w.rowsBetween(-size,-1)
        nxt=nxt.withColumn(f'Mean{size}',F.avg('Demand').over(win)).withColumn(f'Std{size}',F.stddev_pop('Demand').over(win)).withColumn(f'ActiveRatio{size}',F.avg((F.col('Demand')>0).cast('double')).over(win))
    nxt=(nxt.withColumn('Month',F.month('Week').cast('double')).withColumn('WeekOfYear',F.weekofyear('Week').cast('double'))
         .withColumn('PeakSeason',F.month('Week').isin(11,12).cast('double')).withColumn('Baseline',F.col('Mean4'))
         .filter(F.col('Week')==F.lit(nextweek)).join(F.broadcast(stats.select('StockCode','ABC','XYZ')),'StockCode'))
    forecast=final_model.transform(assembler.transform(nxt)).withColumn('SelectedForecast',F.col(pred_col)).select('StockCode','Week','Baseline','RF','SelectedForecast')
    export('next_week_forecast.csv',forecast)
    forecast.write.mode('overwrite').parquet(BASE+'/gold/next_week_forecast')
    result={'status':'passed','application_id':spark.sparkContext.applicationId,'modeled_skus':n_skus,
            'complete_week_start':str(first),'last_complete_week':str(last),'forecast_week':str(nextweek),
            'train_before':TRAIN_END,'test_from':TEST_START,'rows':counts,'scores':scores,'selected_method':selected_method,
            'features':cols,'notes':['Top 300 SKUs selected using training data only, at least 26 active training weeks.',
            'P99 caps refitted on training QuantityOriginal, preventing future preprocessing leakage.',
            'Target is capped positive sales, a proxy for demand, not unobserved lost demand.',
            'Rolling one-week evaluation uses actual previously observed weeks. No random split.',
            'Final model refit after evaluation. Next-week forecast is historical, not current 2026 demand.',
            'ABC XYZ thresholds use selected catalog only; inventory segmentation should later cover full catalog.']}
    (OUT/'steps3_4_result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('STEP4_SUCCESS',json.dumps(result),flush=True)
finally:
    spark.stop()
