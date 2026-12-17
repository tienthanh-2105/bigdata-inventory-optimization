import csv,json,math
from pathlib import Path
from collections import defaultdict
from inventory_engine import allocation

P=Path('/app/output');U=P/'upgrade'
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
r=json.loads((U/'result.json').read_text(encoding='utf-8'))
rows=read(U/'simulation_trace.csv');assert len(rows)==15600
assert len({(x['Policy'],x['Week'],x['StockCode']) for x in rows})==len(rows)
by=defaultdict(list);weekly=defaultdict(lambda:[0.,0.]);initial={}
for x in rows:by[(x['Policy'],x['StockCode'])].append(x)
for (policy,sku),items in by.items():
    items.sort(key=lambda x:x['Week']);last=None
    for x in items:
        d={k:float(x[k]) for k in ('OpeningStock','Received','Demand','Served','LostUnits','EndStock','OrderQty','OrderCostGBP','UnitCostGBP')}
        assert d['EndStock']==d['OpeningStock']+d['Received']-d['Served']
        assert d['LostUnits']==d['Demand']-d['Served'] and 0<=d['Served']<=d['Demand'] and d['EndStock']>=0
        assert d['OrderQty']>=0 and d['OrderQty'].is_integer()
        assert math.isclose(d['OrderCostGBP'],d['OrderQty']*d['UnitCostGBP'],abs_tol=1e-6)
        if last:
            assert d['OpeningStock']==last['EndStock'] and d['Received']==last['OrderQty']
        else:
            if sku in initial:assert initial[sku]==d['OpeningStock']
            initial[sku]=d['OpeningStock']
        weekly[(policy,x['Week'])][0]+=d['OrderCostGBP']
        weekly[(policy,x['Week'])][1]+=d['OpeningStock']+d['Received']+d['OrderQty']
        last=d
for cost,occupied in weekly.values():
    assert cost<=r['budget_gbp_per_week']+1e-5 and occupied<=r['capacity_units']+1e-5
for policy in ('baseline','proposed'):
    part=[x for x in rows if x['Policy']==policy];demand=sum(float(x['Demand']) for x in part)
    assert math.isclose(sum(float(x['Served']) for x in part)/demand,r['simulation'][policy]['fill_rate'],rel_tol=1e-10)
    inv=sum(float(x['EndStock'])*float(x['UnitCostGBP']) for x in part)/26
    assert math.isclose(inv,r['simulation'][policy]['average_inventory_value_gbp'],rel_tol=1e-10)
sample=[{'StockCode':'A','SuggestedQty':100,'UnitCostGBP':3.,'PriorityScore':2.,'MOQ':5,'Eligible':True,'AllocationMode':'partial'}]
assert allocation(sample,31,1000,0)[0]['AllocatedQty']==10
assert allocation(sample,12,1000,0)[0]['AllocatedQty']==0
assert allocation(sample,0,1000,0)[0]['AllocatedQty']==0
assert allocation(sample,1000,1000,1000)[0]['AllocatedQty']==0
assert r['validation_selected']['fill_rate']+1e-10>=r['validation_reference']['fill_rate']
trials=read(U/'policy_trials.csv');assert len(trials)==28
current=next((x for x in trials if x['Reviews']=='/'.join(map(str,r['selected_policy']['reviews'])) and float(x['Scale'])==r['selected_policy']['scale']),None)
if r['selected_policy']['mode']=='upgraded':
    feasible=[float(x['AverageInventoryGBP']) for x in trials if x['Feasible']=='True']
    assert math.isclose(float(current['AverageInventoryGBP']),min(feasible+[r['validation_reference']['average_inventory_value_gbp']]))
# Evaluate forecasts against ORIGINAL sales on identical test origin/SKU pairs.
old=read(P/'test_predictions.csv');chosen={(x['StockCode'],x['Week']):float(x['Prediction']) for x in read(U/'forecasts.csv') if x['Horizon']=='1'}
rf={(x['StockCode'],x['Week']):float(x['Prediction']) for x in read(U/'forecast_candidates.csv') if x['Horizon']=='1' and x['Method']=='RF'}
def score(lookup):
    err=[lookup[(x['StockCode'],x['Week'])]-float(x['OriginalSales']) for x in old]
    den=sum(float(x['OriginalSales']) for x in old)
    return {'wape':sum(abs(e) for e in err)/den,'rmse':math.sqrt(sum(e*e for e in err)/len(err)),'rows':len(err)}
scores={'MA4 bản cũ':score({(x['StockCode'],x['Week']):float(x['Baseline']) for x in old}),
        'RF trực tiếp – lượng bán gốc':score(rf),'Chọn theo nhóm – v2':score(chosen)}
(U/'forecast_scores.json').write_text(json.dumps(scores,ensure_ascii=False,indent=2),encoding='utf-8')
(U/'verification.json').write_text(json.dumps({'status':'passed','ledger_rows':len(rows),'policy_trials':len(trials),'checks':['mass balance','same initialization','delivery timing','budget/capacity','partial allocation/MOQ boundaries','metric reconciliation','validation-only selection','same target forecast comparison']},indent=2))
print('UPGRADE_VERIFIED',json.dumps(scores,ensure_ascii=False))
