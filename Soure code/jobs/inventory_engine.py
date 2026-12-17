"""Deterministic weekly lost-sales simulation; forecasts known before each week."""
import math
from collections import defaultdict
from statistics import mean,pstdev

Z={'AX':2.05,'AY':2.05,'AZ':1.65,'BX':1.65,'BY':1.65,'BZ':1.28,'CX':1.28,'CY':1.28,'CZ':1.04}
LEVEL={'AX':.98,'AY':.98,'AZ':.95,'BX':.95,'BY':.95,'BZ':.90,'CX':.90,'CY':.90,'CZ':.85}

def groups(history):
    values={s:sum(x['OriginalSales'] for x in rows)*rows[-1]['HistoricalPrice'] for s,rows in history.items()}
    total=sum(values.values()) or 1
    cumulative=0.;out={}
    for sku,value in sorted(values.items(),key=lambda x:(-x[1],x[0])):
        abc='A' if cumulative/total<.8 else 'B' if cumulative/total<.95 else 'C'
        cumulative+=value
        qty=[x['OriginalSales'] for x in history[sku]];avg=mean(qty)
        cv=pstdev(qty)/avg if avg else float('inf')
        xyz='X' if cv<=.5 else 'Y' if cv<=1 else 'Z'
        out[sku]=abc+xyz
    return out

def allocation(rows,budget,capacity,occupied):
    if min(budget,capacity,occupied)<0:raise ValueError('Negative constraint')
    if occupied>capacity+1e-6:raise ValueError('Sức chứa nhỏ hơn tồn kho và hàng đang về hiện tại.')
    cash=float(budget);free=int(capacity-occupied)
    out=[dict(r) for r in rows]
    for r in sorted(out,key=lambda r:(-r['PriorityScore'],r['StockCode'])):
        q=r['SuggestedQty'];cost=q*r['UnitCostGBP']
        if r.get('AllocationMode')=='partial':
            affordable=max(0,int((cash+1e-9)//r['UnitCostGBP']))
            take=min(int(q),affordable,free)
            if take<r['MOQ']:take=0
            r['AllocatedQty']=take
            r['OrderCostGBP']=take*r['UnitCostGBP']
            r['AllocationReason']=('Được phân bổ đủ' if take==q and take>0 else
                'Được phân bổ một phần' if take>0 else 'Không cần nhập' if q==0 else 'Vượt ngân sách hoặc sức chứa')
            cash-=r['OrderCostGBP'];free-=take
            continue
        feasible=q>0 and q>=r['MOQ'] and cost<=cash+1e-8 and q<=free
        r['AllocatedQty']=q if feasible else 0
        r['OrderCostGBP']=cost if feasible else 0.
        r['AllocationReason']=('Được phân bổ' if feasible else 'Không cần nhập' if q==0 else
                               'Chưa tới kỳ' if not r['Eligible'] else 'Vượt ngân sách hoặc sức chứa')
        cash-=r['OrderCostGBP'];free-=r['AllocatedQty']
    assert sum(r['OrderCostGBP'] for r in out)<=budget+1e-5
    assert occupied+sum(r['AllocatedQty'] for r in out)<=capacity+1e-5
    return out

def candidates(states,forecasts,history,segments,errors,week_index,policy,lead=1,moq=1):
    out=[]
    for sku,state in states.items():
        group=segments[sku];pred=max(0.,float(forecasts[sku]))
        review=1 if policy=='baseline' else {'A':1,'B':2,'C':4}[group[0]]
        sigma=pstdev([r['OriginalSales'] for r in history[sku][-8:]]) if policy=='baseline' else errors[sku]
        z=1.65 if policy=='baseline' else Z[group]
        ss=z*sigma*math.sqrt(lead);rop=pred*lead+ss
        pipeline=sum(q for _,q in state['orders']);position=state['stock']+pipeline
        due=week_index%review==0;emergency=position<=rop
        eligible=due or emergency
        target=pred*(review+lead)+z*sigma*math.sqrt(review+lead)
        q=max(0,math.ceil(target-position)) if eligible else 0
        if q:q=max(q,moq)
        price=history[sku][-1]['HistoricalPrice'];cost=max(.0001,.6*price)
        risk=max(0.,pred*(review+lead)-position)*price
        score=risk/(cost*q) if q else 0.
        out.append({'StockCode':sku,'ABCXYZ':group,'ForecastUnits':pred,'OnHand':state['stock'],
                    'OnOrder':pipeline,'ReviewWeeks':review,'DaysUntilReview':((review-week_index%review)%review)*7,
                    'DaysToSafety':max(0.,(state['stock']-ss)/(pred/7)) if pred>0 else None,
                    'SafetyStock':math.ceil(ss),'ROP':math.ceil(rop),'SuggestedQty':q,'PriorityScore':score,
                    'UnitCostGBP':cost,'MOQ':moq,'Eligible':eligible,'ServiceTarget':LEVEL[group],
                    'Reason':'Đến kỳ kiểm tra' if due else 'Dưới ngưỡng ROP' if emergency else 'Chưa tới kỳ',
                    'IsSimulated':True})
    return out

def simulate(predictions,history,errors,selected,budget,capacity,lead=1,moq=1):
    weeks=sorted({r['Week'] for r in predictions});skus=sorted({r['StockCode'] for r in predictions})
    before={s:[r for r in history[s] if r['Week']<weeks[0]] for s in skus}
    segments=groups(before);lookup={(r['Week'],r['StockCode']):r for r in predictions}
    initial={s:math.ceil(sum(x['OriginalSales'] for x in before[s][-2:])/2) for s in skus}
    if sum(initial.values())>capacity:raise ValueError('Initial stock exceeds capacity')
    trace=[];summaries={};end_states={};daily=[]
    for policy in ('baseline','proposed'):
        states={s:{'stock':initial[s],'orders':[]} for s in skus}
        past={s:list(before[s]) for s in skus}
        for t,week in enumerate(weeks):
            opening={};received={}
            for s,state in states.items():
                opening[s]=state['stock'];received[s]=sum(q for arrival,q in state['orders'] if arrival==t)
                state['orders']=[(arrival,q) for arrival,q in state['orders'] if arrival>t]
                state['stock']+=received[s]
            col='Baseline' if policy=='baseline' or selected=='baseline' else 'RF'
            forecasts={s:lookup[(week,s)][col] for s in skus}
            occupied=sum(v['stock']+sum(q for _,q in v['orders']) for v in states.values())
            orders=allocation(candidates(states,forecasts,past,segments,errors,t,policy,lead,moq),budget,capacity,occupied)
            for order in orders:
                s=order['StockCode'];state=states[s]
                if order['AllocatedQty']:state['orders'].append((t+lead,order['AllocatedQty']))
                actual=lookup[(week,s)]['OriginalSales'];served=min(actual,state['stock']);state['stock']-=served
                assert state['stock']==opening[s]+received[s]-served
                assert state['stock']>=0
                trace.append({'Policy':policy,'Week':week,'StockCode':s,'ABCXYZ':segments[s],
                              'OpeningStock':opening[s],'Received':received[s],'Demand':actual,'Served':served,
                              'LostUnits':actual-served,'EndStock':state['stock'],'OrderQty':order['AllocatedQty'],
                              'OrderCostGBP':order['OrderCostGBP'],'UnitCostGBP':order['UnitCostGBP']})
                past[s].append(next(r for r in history[s] if r['Week']==week))
            chunk=trace[-len(skus):]
            daily.append({'Policy':policy,'Week':week,'Demand':sum(x['Demand'] for x in chunk),
                          'Served':sum(x['Served'] for x in chunk),'InventoryValueGBP':sum(x['EndStock']*x['UnitCostGBP'] for x in chunk),
                          'OrderCostGBP':sum(x['OrderCostGBP'] for x in chunk)})
        part=[r for r in trace if r['Policy']==policy];demand=sum(r['Demand'] for r in part)
        fill=sum(r['Served'] for r in part)/demand if demand else 1.
        group_checks=[]
        for g in sorted(set(segments.values())):
            pp=[r for r in part if r['ABCXYZ']==g];den=sum(r['Demand'] for r in pp)
            group_checks.append({'Group':g,'FillRate':sum(r['Served'] for r in pp)/den if den else 1.,'Target':LEVEL[g]})
        summaries[policy]={'fill_rate':fill,'stockout_rate':sum(r['LostUnits']>0 for r in part)/len(part),
                           'lost_units':sum(r['LostUnits'] for r in part),
                           'average_inventory_value_gbp':sum(r['EndStock']*r['UnitCostGBP'] for r in part)/len(weeks),
                           'purchased_value_gbp':sum(r['OrderCostGBP'] for r in part),
                           'groups':group_checks}
        end_states[policy]=states
    return summaries,trace,daily,end_states,weeks
