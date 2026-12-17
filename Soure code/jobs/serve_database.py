import json
from pathlib import Path
import duckdb
import pandas as pd

p=Path('/app/output');db=duckdb.connect(str(p/'warehouse.duckdb'))
try:
    for name,file in [('inventory_plan','inventory_plan.csv'),('plan_candidates','inventory_plan_candidates.csv'),
                      ('simulation_weekly','simulation_weekly.csv'),('predictions','test_predictions.csv'),
                      ('countries','country_sales.csv'),('feature_importance','feature_importance.csv')]:
        data=pd.read_csv(p/file,dtype={'StockCode':str})
        db.register('incoming',data);db.execute(f'CREATE OR REPLACE TABLE {name} AS SELECT * FROM incoming');db.unregister('incoming')
    assert db.execute('select count(*) from inventory_plan').fetchone()[0]==300
    if (p/'upgrade/forecasts.csv').exists():
        data=pd.read_csv(p/'upgrade/forecasts.csv',dtype={'StockCode':str})
        db.register('incoming',data);db.execute('CREATE OR REPLACE TABLE forecast_upgrade AS SELECT * FROM incoming');db.unregister('incoming')
    db.execute('CHECKPOINT')
finally:db.close()
print('SERVING_DATABASE_READY')
