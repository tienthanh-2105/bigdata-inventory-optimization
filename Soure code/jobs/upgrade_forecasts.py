"""Original-sales targets, direct cumulative horizons and chronological selection.

March 7-April 18 origins select forecast and calibrate reserves; April 25-May 30
select inventory policy. June-November is a retrospective re-evaluation of an
already inspected test set, not a new unseen confirmation set.
"""
import csv,json,math
from pathlib import Path
from datetime import date,timedelta
from collections import defaultdict
from pyspark.sql import SparkSession,Window,functions as F
from pyspark.ml.feature import VectorAssembler
from pyspark.ml.regression import RandomForestRegressor

P=Path('/app/output');U=P/'upgrade';U.mkdir(exist_ok=True)
def dump(name,rows):
    with (U/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def read(name):
    with (P/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
from inventory_engine import groups
history=defaultdict(list)
for r in read('inventory_history.csv'):
    for c in ('OriginalSales','Demand','HistoricalPrice'):r[c]=float(r[c])
    history[r['StockCode']].append(r)
for rows in history.values():rows.sort(key=lambda r:r['Week'])
segments=groups({s:[r for r in rows if r['Week']<'2011-03-07'] for s,rows in history.items()})
series={(s,r['Week']):r['OriginalSales'] for s,rows in history.items() for r in rows}
HORIZONS=(1,2,3,5)
s=(SparkSession.builder.appName('Detai6-Upgrade-Direct-Horizon-RF')
   .config('spark.hadoop.fs.defaultFS','hdfs://namenode:8020').config('spark.hadoop.dfs.replication','2')
   .config('spark.sql.shuffle.partitions','6').getOrCreate());s.sparkContext.setLogLevel('WARN')
base='hdfs://namenode:8020/detai6'
try:
    panel=s.read.parquet(base+'/features/weekly_panel').select('StockCode','Week','OriginalSales','HistoricalPrice')
    last=panel.agg(F.max('Week')).first()[0];nextweek=last+timedelta(days=7)
    nxt=panel.filter(F.col('Week')==F.lit(last)).withColumn('Week',F.lit(nextweek)).withColumn('OriginalSales',F.lit(None).cast('double'))
    panel=panel.unionByName(nxt)
    w=Window.partitionBy('StockCode').orderBy('Week');feat=panel
    cols=[]
    for lag in (1,2,4,8,13,52):
        name=f'Lag{lag}';feat=feat.withColumn(name,F.lag('OriginalSales',lag).over(w));cols.append(name)
    for n in (4,8,13):
        win=w.rowsBetween(-n,-1)
        for name,expr in [(f'Mean{n}',F.avg('OriginalSales').over(win)),(f'Std{n}',F.stddev_pop('OriginalSales').over(win)),
                          (f'Active{n}',F.avg((F.col('OriginalSales')>0).cast('double')).over(win))]:
            feat=feat.withColumn(name,expr);cols.append(name)
    feat=(feat.withColumn('Month',F.month('Week').cast('double')).withColumn('WeekOfYear',F.weekofyear('Week').cast('double'))
          .withColumn('SeasonSin',F.sin(2*math.pi*F.weekofyear('Week')/52))
          .withColumn('SeasonCos',F.cos(2*math.pi*F.weekofyear('Week')/52))
          .withColumn('Peak',F.month('Week').isin(11,12).cast('double'))
          .withColumn('PastWeeks',F.count('OriginalSales').over(w.rowsBetween(Window.unboundedPreceding,-1))))
    cols+=['Month','WeekOfYear','SeasonSin','SeasonCos','Peak','HistoricalPrice']
    feat=feat.withColumn('Lag52',F.coalesce('Lag52','Mean13')).filter(F.col('PastWeeks')>=13).fillna(0.,subset=cols)
    assemble=VectorAssembler(inputCols=cols,outputCol='features')
    rf_predictions={};models=[]
    for h in HORIZONS:
        forward=w.rowsBetween(0,h-1)
        # Labels come from panel BEFORE filtering rows to preserve proper horizons.
        labels=panel.withColumn('Label',F.sum('OriginalSales').over(forward)).withColumn('Available',F.count('OriginalSales').over(forward)).select('StockCode','Week','Label','Available')
        df=assemble.transform(feat.join(labels,['StockCode','Week'])).cache()
        train=df.filter((F.date_add('Week',7*(h-1))<F.lit('2011-03-07'))&(F.col('Available')==h))
        configs=[(40,6),(60,8)] if h==1 else [chosen_rf]
        scored=[]
        for trees,depth in configs:
            model=RandomForestRegressor(labelCol='Label',predictionCol='RF',numTrees=trees,maxDepth=depth,minInstancesPerNode=5,seed=42).fit(train)
            pred=model.transform(df.filter(F.col('Week')>=F.lit('2011-03-07')))
            valid=pred.filter((F.date_add('Week',7*(h-1))<F.lit('2011-04-25'))&(F.col('Available')==h))
            m=valid.agg((F.sum(F.abs(F.col('RF')-F.col('Label')))/F.sum('Label')).alias('wape')).first()[0]
            scored.append((float(m),trees,depth,model))
        best=min(scored,key=lambda x:x[0]);chosen_rf=(best[1],best[2])
        model=best[3];model.write().overwrite().save(base+f'/models/upgrade/rf_h{h}')
        for r in model.transform(df.filter(F.col('Week')>=F.lit('2011-03-07'))).select('StockCode','Week','RF').collect():
            rf_predictions[(r.StockCode,str(r.Week),h)]=max(0.,float(r.RF))
        models.append({'Horizon':h,'Trees':best[1],'MaxDepth':best[2],'ValidationWAPE':best[0],'Candidates':[(a,b,c) for a,b,c,_ in scored]})
        print('DIRECT_HORIZON_READY',h,best[:3],flush=True);df.unpersist()
    predictions=[];error_samples=defaultdict(list)
    for sku,rows in history.items():
        for dt in [date.fromisoformat(r['Week']) for r in rows if r['Week']>='2011-03-07']+[nextweek]:
            week=str(dt);past=[r['OriginalSales'] for r in rows if r['Week']<week]
            if len(past)<13:continue
            for h in HORIZONS:
                estimates={}
                for n in (4,8):
                    sequence=list(past);total=0.
                    for k in range(h):
                        q=sum(sequence[-n:])/n;total+=q;sequence.append(q)
                    estimates[f'MA{n}']=total
                estimates['Seasonal52']=sum(series.get((sku,str(dt+timedelta(weeks=k-52))),sum(past[-4:])/4) for k in range(h))
                estimates['RF']=rf_predictions[(sku,week,h)]
                actuals=[series.get((sku,str(dt+timedelta(weeks=k)))) for k in range(h)]
                actual=sum(actuals) if all(v is not None for v in actuals) else None
                for method,value in estimates.items():
                    row={'StockCode':sku,'Week':week,'Horizon':h,'Group':segments[sku],'Method':method,'Prediction':max(0.,value),'Actual':actual}
                    predictions.append(row)
                    if actual is not None and dt+timedelta(weeks=h-1)<date(2011,4,25):
                        error_samples[(segments[sku],h,method)].append(actual-value)
    selections={};selection_rows=[]
    for group in sorted(set(segments.values())):
        for h in HORIZONS:
            choices=[]
            for method in ('MA4','MA8','Seasonal52','RF'):
                rows=[r for r in predictions if r['Group']==group and r['Horizon']==h and r['Method']==method and r['Actual'] is not None and date.fromisoformat(r['Week'])+timedelta(weeks=h-1)<date(2011,4,25)]
                den=sum(r['Actual'] for r in rows)
                score=sum(abs(r['Actual']-r['Prediction']) for r in rows)/den if den else float('inf')
                choices.append((score,method))
                selection_rows.append({'Group':group,'Horizon':h,'Method':method,'WAPE':score,'Rows':len(rows)})
            selections[(group,h)]=min(choices)[1]
    chosen=[]
    for r in predictions:
        if r['Method']!=selections[(r['Group'],r['Horizon'])]:continue
        errs=error_samples[(r['Group'],r['Horizon'],r['Method'])]
        rmse=math.sqrt(sum(e*e for e in errs)/len(errs)) if errs else 0.
        chosen.append({**r,'CalibrationRMSE':rmse})
    dump('forecast_candidates.csv',predictions);dump('forecast_selection.csv',selection_rows);dump('forecasts.csv',chosen)
    (U/'forecast_metadata.json').write_text(json.dumps({'status':'passed','models':models,'selection_before':'2011-04-25','policy_validation_from':'2011-04-25','test_from':'2011-06-06','forecast_week':str(nextweek),'features':cols,
       'test_status':'Retrospective: this test period was already inspected in v1.',
       'target':'OriginalSales; horizon is cumulative original positive sales, no P99 target mismatch.'},indent=2))
    print('UPGRADED_FORECASTS_READY',len(chosen),flush=True)
finally:s.stop()
