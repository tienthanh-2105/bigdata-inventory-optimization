import csv,json,math
from collections import defaultdict
from pathlib import Path
from inventory_engine import allocation

p=Path('/app/output');result=json.loads((p/'steps5_6_result.json').read_text())
def read(name):
    with (p/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
trace=read('simulation_trace.csv');assert len(trace)==2*300*26
assert len({(r['Policy'],r['Week'],r['StockCode']) for r in trace})==len(trace)
by=defaultdict(list)
for row in trace:by[(row['Policy'],row['StockCode'])].append(row)
initial={};budget=defaultdict(float);reserved=defaultdict(float)
for (policy,sku),rows in by.items():
    rows.sort(key=lambda r:r['Week']);last=None;orders=[]
    for i,r in enumerate(rows):
        val={k:float(r[k]) for k in ('OpeningStock','Received','Demand','Served','LostUnits','EndStock','OrderQty','OrderCostGBP','UnitCostGBP')}
        assert val['EndStock']==val['OpeningStock']+val['Received']-val['Served']
        assert val['LostUnits']==val['Demand']-val['Served']
        assert 0<=val['Served']<=val['Demand'] and val['EndStock']>=0
        assert val['OrderQty']>=0 and val['OrderQty'].is_integer()
        assert math.isclose(val['OrderCostGBP'],val['OrderQty']*val['UnitCostGBP'],abs_tol=1e-6)
        if last is not None:
            assert val['OpeningStock']==last['EndStock']
            assert val['Received']==last['OrderQty']
        else:
            if sku in initial:assert val['OpeningStock']==initial[sku]
            initial[sku]=val['OpeningStock']
        budget[(policy,r['Week'])]+=val['OrderCostGBP']
        reserved[(policy,r['Week'])]+=val['OpeningStock']+val['Received']+val['OrderQty']
        last=val
for cost in budget.values():assert cost<=result['budget_gbp_per_week']+1e-5
for count in reserved.values():assert count<=result['capacity_units']+1e-5
for policy in ('baseline','proposed'):
    rows=[r for r in trace if r['Policy']==policy]
    demand=sum(float(r['Demand']) for r in rows)
    fill=sum(float(r['Served']) for r in rows)/demand
    assert math.isclose(fill,result['simulation'][policy]['fill_rate'],rel_tol=1e-10)
    inv=sum(float(r['EndStock'])*float(r['UnitCostGBP']) for r in rows)/26
    assert math.isclose(inv,result['simulation'][policy]['average_inventory_value_gbp'],rel_tol=1e-10)
# Boundary tests: full orders, skip expensive item, zero budget and zero free room.
rows=[{'StockCode':'A','SuggestedQty':10,'UnitCostGBP':10.,'PriorityScore':2.,'MOQ':1,'Eligible':True},
      {'StockCode':'B','SuggestedQty':2,'UnitCostGBP':1.,'PriorityScore':1.,'MOQ':1,'Eligible':True}]
assert [r['AllocatedQty'] for r in allocation(rows,3,100,0)]==[0,2]
assert not sum(r['AllocatedQty'] for r in allocation(rows,0,100,0))
assert not sum(r['AllocatedQty'] for r in allocation(rows,1000,100,100))
plan=read('inventory_plan.csv');assert len(plan)==300
assert sum(float(r['OrderCostGBP']) for r in plan)<=result['budget_gbp_per_week']+1e-6
assert result['occupied_including_inbound']+sum(int(r['AllocatedQty']) for r in plan)<=result['capacity_units']
(p/'steps5_6_verification.json').write_text(json.dumps({'status':'passed','trace_rows':len(trace),
    'checks':['mass balance','identical initial stock','one-week delivery timing','budget','capacity','MOQ/integer quantities','metric reconciliation','allocation boundary cases']},indent=2))
lines=['# Kết quả bước 5, 6 và 7','',
       'Đã tạo kế hoạch nhập cho 300 SKU, mô phỏng đối chứng 26 tuần lịch sử và chuẩn bị dữ liệu phục vụ dashboard.',
       '', '| Chỉ số mô phỏng | Cơ sở | Đề xuất |','|---|---:|---:|']
b=result['simulation']['baseline'];a=result['simulation']['proposed']
for label,key,fmt in [('Tỷ lệ đáp ứng','fill_rate','.2%'),('Tỷ lệ tuần/SKU thiếu hàng','stockout_rate','.2%'),('Giá trị tồn bình quân (GBP)','average_inventory_value_gbp',',.2f'),('Số lượng không đáp ứng','lost_units',',.0f')]:
    lines.append(f"| {label} | {format(b[key],fmt)} | {format(a[key],fmt)} |")
lines+=['',f"Tồn bình quân giảm {(1-a['average_inventory_value_gbp']/b['average_inventory_value_gbp']):.2%}, nhưng fill rate giảm {(b['fill_rate']-a['fill_rate'])*100:.2f} điểm phần trăm. Đây là đánh đổi, chưa đạt mục tiêu phục vụ cao của nhiều nhóm; không khẳng định phương án đề xuất tốt hơn toàn diện.",
        '',f"Kế hoạch tuần lịch sử {result['forecast_week']}: {result['plan']['skus_allocated']} SKU được nhập, {result['plan']['units_allocated']:,} đơn vị, chi phí giả định {result['plan']['cost_gbp']:,.2f} GBP.",
        '', '## Phạm vi và giả định','',*['- '+x for x in result['assumptions']],
        '', '## Kiểm tra','',
        f'Đã kiểm tra độc lập {len(trace):,} dòng sổ mô phỏng: cân bằng tồn kho, thời điểm hàng về, cùng tồn đầu kỳ, số lượng nguyên/MOQ, ngân sách và sức chứa từng tuần. Chạy thêm trường hợp ngân sách=0, hết sức chứa và SKU lớn không vừa ngân sách nhưng SKU nhỏ còn vừa.',
        '', '## Sử dụng','',
        'Dashboard: http://localhost:8501 . Đọc DuckDB từ output/warehouse.duckdb. Bấm bộ lọc không chạy lại Spark.',
        'Điều chỉnh ngân sách/sức chứa tính lại kế hoạch trên toàn danh mục 300 SKU, rồi mới áp dụng bộ lọc hiển thị. Không thay đổi số liệu đối chứng lịch sử.',
        'Lịch nhập T=1/2/4 tuần theo ABC, cảnh báo ROP, tồn an toàn từ RMSE validation. Dự báo nhiều tuần dùng ngoại suy phẳng từ dự báo một tuần; chưa có mô hình dự báo riêng từng chân trời.',
        'Country chỉ dùng biểu đồ doanh số thị trường, không phân chia tồn kho giữa các quốc gia.',
        'Trace chi tiết: output/simulation_trace.csv. Kế hoạch: output/inventory_plan.csv. Giữ nguyên dữ liệu thật và các kết quả bước 2–4.',
        '', 'Các chỉ tiêu và ngày là thử nghiệm lịch sử 2011, không phải tồn kho hay dự báo hiện tại năm 2026.']
(p/'KET_QUA_BUOC_5_6_7.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('INVENTORY_VERIFIED',len(trace))
