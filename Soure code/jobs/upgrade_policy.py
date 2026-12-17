"""Calibrate/tune BEFORE test; preserve v1 and compare retrospective test once."""
import csv,json,math,copy,shutil
from pathlib import Path
from collections import defaultdict
from statistics import mean
from datetime import date,timedelta
from inventory_engine import groups,candidates,allocation,Z,LEVEL

P=Path('/app/output');U=P/'upgrade'
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
history=defaultdict(list)
for row in read(P/'inventory_history.csv'):
    for c in ('Demand','OriginalSales','HistoricalPrice'):row[c]=float(row[c])
    history[row['StockCode']].append(row)
for rows in history.values():rows.sort(key=lambda r:r['Week'])
old_lookup={}
for path in ('validation_predictions.csv','test_predictions.csv'):
    for row in read(P/path):old_lookup[(row['StockCode'],row['Week'])]=float(row['Baseline'])
forecasts={};sku_errors=defaultdict(list)
for row in read(U/'forecasts.csv'):
    key=(row['StockCode'],row['Week'],int(row['Horizon']))
    forecasts[key]=float(row['Prediction'])
    if row['Actual'] and date.fromisoformat(row['Week'])+timedelta(weeks=int(row['Horizon'])-1)<date(2011,4,25):
        adjusted=max(forecasts[(row['StockCode'],row['Week'],h)] for h in (1,2,3,5) if h<=int(row['Horizon']))
        sku_errors[(row['StockCode'],int(row['Horizon']))].append(float(row['Actual'])-adjusted)
calibration={key:math.sqrt(sum(e*e for e in values)/len(values)) for key,values in sku_errors.items()}
assert len(calibration)==len(history)*4
cfg=json.loads(Path('/input/04_cau_hinh_mo_phong.json').read_text(encoding='utf-8'))
B=float(cfg['BudgetGBPPerReview']);C=int(cfg['CapacityUnits']);MOQ=int(cfg['MOQ'])
assert int(cfg['LeadTimeDays'])==7,'This weekly experiment requires lead time 7 days.'
observations={(s,r['Week']):r for s,rows in history.items() for r in rows}
allweeks=sorted({r['Week'] for rows in history.values() for r in rows})
validation=[w for w in allweeks if '2011-04-25'<=w<'2011-06-06']
test=[w for w in allweeks if w>='2011-06-06']

def forecast(sku,week,h):
    # Independently selected horizon models may cross; enforce nondecreasing totals.
    return max(forecasts[(sku,week,k)] for k in (1,2,3,5) if k<=h)

def make_candidates(states,past,segments,week,t,config):
    if config['mode']=='legacy':
        return candidates(states,{sku:old_lookup[(sku,week)] for sku in states},past,segments,{},t,'baseline')
    result=[]
    for sku,state in states.items():
        group=segments[sku];review=config['reviews']['ABC'.index(group[0])];h=review+1
        pred=forecast(sku,week,1);cover=forecast(sku,week,h)
        ss=Z[group]*config['scale']*calibration[(sku,1)]
        reserve=Z[group]*config['scale']*calibration[(sku,h)]
        inbound=sum(q for _,q in state['orders']);position=state['stock']+inbound
        due=t%review==0;emergency=position<=pred+ss;eligible=due or emergency
        q=max(0,math.ceil(cover+reserve-position)) if eligible else 0
        if q:q=max(q,MOQ)
        price=past[sku][-1]['HistoricalPrice'];cost=max(.0001,price*.6)
        urgency=max(0.,pred+ss-position)/max(pred,1.)
        score=urgency*LEVEL[group]+max(0.,cover-position)/max(cover,1.)*.01
        result.append({'StockCode':sku,'ABCXYZ':group,'ForecastUnits':pred,'OnHand':state['stock'],'OnOrder':inbound,
          'ReviewWeeks':review,'DaysUntilReview':((review-t%review)%review)*7,
          'DaysToSafety':max(0.,(state['stock']-ss)/(pred/7)) if pred else None,'SafetyStock':math.ceil(ss),
          'ROP':math.ceil(pred+ss),'SuggestedQty':q,'PriorityScore':score,'UnitCostGBP':cost,'MOQ':MOQ,
          'Eligible':eligible,'ServiceTarget':LEVEL[group],'Reason':'Đến kỳ kiểm tra' if due else 'Dưới ROP' if emergency else 'Chưa tới kỳ',
          'IsSimulated':True,'AllocationMode':'partial','CoverForecastUnits':cover,'CoverSafetyStock':math.ceil(reserve)})
    return result

def run(weeks,config,keep=False):
    past={sku:[r for r in rows if r['Week']<weeks[0]] for sku,rows in history.items()}
    segments=groups(past);states={sku:{'stock':math.ceil(sum(r['OriginalSales'] for r in rows[-2:])/2),'orders':[]} for sku,rows in past.items()}
    trace=[];daily=[];demand=served_total=stockouts=inventory=spend=0.
    group_totals=defaultdict(lambda:[0.,0.])
    for t,week in enumerate(weeks):
        opening={};received={}
        for sku,state in states.items():
            opening[sku]=state['stock'];received[sku]=sum(q for arrival,q in state['orders'] if arrival==t)
            state['stock']+=received[sku];state['orders']=[(a,q) for a,q in state['orders'] if a>t]
        occupied=sum(s['stock']+sum(q for _,q in s['orders']) for s in states.values())
        orders=allocation(make_candidates(states,past,segments,week,t,config),B,C,occupied)
        week_demand=week_served=week_inventory=week_spend=0.
        for order in orders:
            sku=order['StockCode'];state=states[sku];actual=observations[(sku,week)]['OriginalSales']
            if order['AllocatedQty']:state['orders'].append((t+1,order['AllocatedQty']))
            served=min(state['stock'],actual);state['stock']-=served
            assert state['stock']==opening[sku]+received[sku]-served and state['stock']>=0
            demand+=actual;served_total+=served;stockouts+=int(served<actual)
            value=state['stock']*order['UnitCostGBP'];inventory+=value;spend+=order['OrderCostGBP']
            group_totals[segments[sku]][0]+=actual;group_totals[segments[sku]][1]+=served
            week_demand+=actual;week_served+=served;week_inventory+=value;week_spend+=order['OrderCostGBP']
            if keep:trace.append({'Week':week,'StockCode':sku,'ABCXYZ':segments[sku],'OpeningStock':opening[sku],
                'Received':received[sku],'Demand':actual,'Served':served,'LostUnits':actual-served,'EndStock':state['stock'],
                'OrderQty':order['AllocatedQty'],'OrderCostGBP':order['OrderCostGBP'],'UnitCostGBP':order['UnitCostGBP']})
            past[sku].append(observations[(sku,week)])
        daily.append({'Week':week,'Demand':week_demand,'Served':week_served,'InventoryValueGBP':week_inventory,'OrderCostGBP':week_spend})
    summary={'fill_rate':served_total/demand,'stockout_rate':stockouts/(len(weeks)*len(states)),
             'lost_units':demand-served_total,'average_inventory_value_gbp':inventory/len(weeks),'purchased_value_gbp':spend,
             'groups':[{'Group':g,'FillRate':v[1]/v[0] if v[0] else 1.,'Target':LEVEL[g]} for g,v in sorted(group_totals.items())]}
    return summary,trace,daily,states,past,segments

legacy={'mode':'legacy','reviews':[1,1,1],'scale':1.}
reference=run(validation,legacy)[0];trials=[];configs=[]
for reviews in ([1,1,1],[1,1,2],[1,2,2],[1,2,4]):
    for scale in (0.,.25,.5,.75,1.,1.5,2.):
        conf={'mode':'upgraded','reviews':reviews,'scale':scale}
        score=run(validation,conf)[0]
        trials.append({'Reviews':'/'.join(map(str,reviews)),'Scale':scale,'FillRate':score['fill_rate'],
                       'AverageInventoryGBP':score['average_inventory_value_gbp'],'Feasible':score['fill_rate']>=reference['fill_rate']})
        configs.append((conf,score))
feasible=[(conf,score) for conf,score in configs if score['fill_rate']>=reference['fill_rate']]
# Include baseline as a genuine fallback; select solely on policy validation.
pool=feasible+[(legacy,reference)]
chosen,selection=min(pool,key=lambda x:(x[1]['average_inventory_value_gbp'],-x[1]['fill_rate']))
baseline,btrace,bweekly,_,_,_=run(test,legacy,True)
proposed,ptrace,pweekly,states,past,segments=run(test,chosen,True)
old=json.loads((P/'steps5_6_result.json').read_text(encoding='utf-8'))
assert math.isclose(baseline['fill_rate'],old['simulation']['baseline']['fill_rate'],rel_tol=1e-10)
nextweek=json.loads((U/'forecast_metadata.json').read_text())['forecast_week'];t=len(test)
for state in states.values():
    state['stock']+=sum(q for a,q in state['orders'] if a==t);state['orders']=[(a,q) for a,q in state['orders'] if a>t]
if chosen['mode']=='legacy':
    # Retained baseline forecast at future week for an unchanged fallback policy.
    for row in read(P/'next_week_forecast.csv'):old_lookup[(row['StockCode'],nextweek)]=float(row['Baseline'])
raw=make_candidates(states,past,segments,nextweek,t,chosen)
occupied=sum(s['stock']+sum(q for _,q in s['orders']) for s in states.values())
plan=allocation(raw,B,C,occupied)
for r in plan:r.update(PlanWeek=nextweek,Warehouse_ID='Warehouse_01')
for policy,rows in [('baseline',btrace),('proposed',ptrace)]:
    for r in rows:r['Policy']=policy
for policy,rows in [('baseline',bweekly),('proposed',pweekly)]:
    for r in rows:r['Policy']=policy
write(U/'policy_trials.csv',trials);write(U/'inventory_plan.csv',plan);write(U/'simulation_trace.csv',btrace+ptrace);write(U/'simulation_weekly.csv',bweekly+pweekly)
assumptions=[
    'Kịch bản giả lập cho 300 SKU, dùng lượng bán gốc làm đại diện nhu cầu; không biết nhu cầu mất do kho thực tế hết hàng.',
    'Dự báo được chọn theo nhóm ABC–XYZ và chân trời 1/2/3/5 tuần, so sánh MA4, MA8, mùa vụ 52 tuần và Random Forest dự báo cộng dồn trực tiếp.',
    'Chỉ dùng dữ liệu trước 07/03/2011 để huấn luyện. Phần validation trước 25/04/2011 chọn dự báo và hiệu chỉnh sai số theo lượng bán gốc.',
    'Giai đoạn 25/04–30/05/2011 chọn chu kỳ nhập và hệ số dự trữ: ưu tiên tỷ lệ đáp ứng không thấp hơn cơ sở, sau đó giảm tồn bình quân; có phương án giữ chính sách cơ sở nếu chưa cải thiện.',
    'Kỳ kiểm định 06/06–28/11/2011 đã được xem ở bản trước. Kết quả lần này là đánh giá lại hồi cứu, chưa phải kiểm chứng trên dữ liệu mới chưa từng xem.',
    'Hai chính sách có cùng tồn đầu kỳ, ngân sách và sức chứa; hàng đặt trước bán tuần t về trước bán tuần t+1. Nhu cầu không phục vụ được tính là mất bán.',
    'Chính sách nâng cấp cho nhập một phần theo thứ tự ưu tiên khi thiếu nguồn lực, tuân thủ MOQ; dự trữ dùng sai số cộng dồn đúng chân trời và đúng lượng bán gốc.',
    'Dự báo cộng dồn được điều chỉnh không giảm khi chân trời tăng. Phương pháp trung bình trượt dự báo nhiều bước theo cách đệ quy; không mặc định nhân một dự báo tuần cho mọi chân trời.',
    'Mức phục vụ theo ABC–XYZ là mục tiêu đối chiếu, không được bảo đảm khi nguồn lực thiếu. Phép so sánh thay đổi cả dự báo và chính sách, không tách riêng tác động từng thành phần.',
    'Đây là kịch bản lịch sử năm 2011, không phải tồn kho hoặc dự báo hiện tại. Country là quốc gia khách hàng, không phải kho.'
]
result={'status':'passed','version':'upgrade_v2','modeled_skus':300,'weeks':len(test),'test_from':test[0],'test_to':test[-1],
    'forecast_week':nextweek,'selected_forecast':'theo nhóm / chân trời (v2)','budget_gbp_per_week':B,'capacity_units':C,
    'occupied_including_inbound':occupied,'simulation':{'baseline':baseline,'proposed':proposed},
    'plan':{'skus_allocated':sum(r['AllocatedQty']>0 for r in plan),'units_allocated':sum(r['AllocatedQty'] for r in plan),'cost_gbp':sum(r['OrderCostGBP'] for r in plan)},
    'selected_policy':chosen,'validation_reference':reference,'validation_selected':selection,
    'selection_rule':'Min inventory among validation policies with fill rate >= baseline, including baseline fallback.',
    'assumptions':assumptions}
(U/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
write(U/'calibration.csv',[{'StockCode':sku,'Horizon':h,'RMSEOriginalSales':rmse,'Samples':len(sku_errors[(sku,h)])} for (sku,h),rmse in sorted(calibration.items())])
print('POLICY_UPGRADE_READY',json.dumps(result,ensure_ascii=False),flush=True)
