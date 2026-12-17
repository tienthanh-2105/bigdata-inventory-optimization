import csv,json,math
from collections import defaultdict
from pathlib import Path
from inventory_engine import simulate,groups,candidates,allocation

P=Path('/app/output')
def read(name):
    with (P/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(name,rows):
    with (P/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

cfg=json.loads(Path('/input/04_cau_hinh_mo_phong.json').read_text(encoding='utf-8'))
forecast_result=json.loads((P/'steps3_4_result.json').read_text())
history=defaultdict(list)
for r in read('inventory_history.csv'):
    for k in ('Demand','OriginalSales','HistoricalPrice'):r[k]=float(r[k])
    history[r['StockCode']].append(r)
for rows in history.values():rows.sort(key=lambda x:x['Week'])
predictions=read('test_predictions.csv')
for r in predictions:
    for k in ('Demand','OriginalSales','Baseline','RF'):r[k]=float(r[k])
errors={r['StockCode']:float(r['ValidationRMSE']) for r in read('validation_errors_by_sku.csv')}
budget=cfg['BudgetGBPPerReview'];capacity=cfg['CapacityUnits'];lead=math.ceil(cfg['LeadTimeDays']/7)
summary,trace,weekly,states,weeks=simulate(predictions,history,errors,forecast_result['selected_method'],budget,capacity,lead,cfg['MOQ'])
next_states=states['proposed'];t=len(weeks)
for state in next_states.values():
    state['stock']+=sum(q for arrival,q in state['orders'] if arrival==t)
    state['orders']=[(arrival,q) for arrival,q in state['orders'] if arrival>t]
future=read('next_week_forecast.csv')
forecasts={r['StockCode']:float(r['SelectedForecast']) for r in future}
segment=groups(history)
raw=candidates(next_states,forecasts,history,segment,errors,t,'proposed',lead,cfg['MOQ'])
occupied=sum(s['stock']+sum(q for _,q in s['orders']) for s in next_states.values())
plan=allocation(raw,budget,capacity,occupied)
for row in plan:row.update(PlanWeek=forecast_result['forecast_week'],Warehouse_ID='Warehouse_01')
write('inventory_plan_candidates.csv',plan)
write('inventory_plan.csv',sorted(plan,key=lambda r:(-r['PriorityScore'],r['StockCode'])))
write('simulation_trace.csv',trace);write('simulation_weekly.csv',weekly)
result={'status':'passed','modeled_skus':len(plan),'weeks':len(weeks),'test_from':weeks[0],
        'test_to':weeks[-1],'forecast_week':forecast_result['forecast_week'],
        'selected_forecast':forecast_result['selected_method'],'budget_gbp_per_week':budget,
        'capacity_units':capacity,'occupied_including_inbound':occupied,
        'simulation':summary,'plan':{'skus_allocated':sum(r['AllocatedQty']>0 for r in plan),
        'units_allocated':sum(r['AllocatedQty'] for r in plan),'cost_gbp':sum(r['OrderCostGBP'] for r in plan)},
        'assumptions':['Kho giả lập chỉ bao gồm 300 mã sản phẩm (SKU) đã chọn, chưa bao phủ toàn bộ 4.907 SKU.',
          'Tồn đầu kỳ ngày 06/06/2011 bằng lượng bán trung bình của hai tuần đầy đủ liền trước, làm tròn lên; hai chính sách được khởi tạo cùng một mức tồn.',
          'Lượng bán gốc (OriginalSales) là số lượng bán dương đã ghi nhận, được dùng để ước lượng nhu cầu. Dữ liệu không cho biết nhu cầu bị mất do hết hàng.',
          'Thời gian chờ hàng là một tuần: đơn đặt trước khi bán ở tuần t sẽ về trước khi bán ở tuần t+1. Nhu cầu không đáp ứng được tính là mất bán, không chuyển thành đơn chờ.',
          'Dự báo tuần t chỉ dùng dữ liệu của các tuần trước. Nhu cầu trong nhiều tuần được ước lượng bằng dự báo một tuần nhân với tổng chu kỳ kiểm tra và thời gian chờ hàng (T+L), giả định tốc độ bán không đổi.',
          'Chính sách đối chứng dùng trung bình trượt bốn tuần, kiểm tra hàng tuần, hệ số dự trữ z=1,65 và độ lệch chuẩn lượng bán của tám tuần gần nhất.',
          'Chính sách đề xuất dùng phương pháp dự báo được chọn ở bước 4; kiểm tra mỗi 1/2/4 tuần theo nhóm ABC, với mức dự trữ theo ABC–XYZ; dùng sai số RMSE trên tập chọn mô hình và cảnh báo khi chạm điểm đặt hàng lại (ROP).',
          'Hai chính sách áp dụng cùng ngân sách và sức chứa. Khi duyệt nhập, sức chứa được tính thận trọng bằng tồn hiện có cộng toàn bộ hàng đang về và đơn nhập mới.',
          'Phân bổ theo thứ tự ưu tiên: nhập đủ lượng Q của một SKU hoặc hoãn nhập; bỏ qua SKU không đủ nguồn lực và xét tiếp SKU khác. Lượng đặt tối thiểu (MOQ) là 1. Đây là giải thuật tham lam gần đúng cho bài toán ba lô.',
          'Mức phục vụ là mục tiêu đối chiếu, không được bảo đảm luôn đạt; kết quả hiển thị rõ những nhóm chưa đạt mục tiêu.',
          'Phép so sánh đồng thời thay đổi quy tắc đặt hàng và dự trữ, nên không tách riêng được tác động của mô hình học máy.',
          'Trạng thái dùng để lập kế hoạch lấy từ cuối mô phỏng chính sách đề xuất, cộng hàng nhận vào đầu tuần kế tiếp; đây là tồn kho giả lập trong lịch sử.']}
(P/'steps5_6_result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
