"""Promote verified outputs; preserve prior data and serving DB once."""
import json,shutil
from pathlib import Path
P=Path('/app/output');U=P/'upgrade';archive=U/'baseline_v1';archive.mkdir(exist_ok=True)
assert json.loads((U/'verification.json').read_text())['status']=='passed'
files=['steps5_6_result.json','inventory_plan.csv','inventory_plan_candidates.csv','simulation_trace.csv','simulation_weekly.csv','warehouse.duckdb','KET_QUA_BUOC_5_6_7.md','steps5_6_verification.json']
for name in files:
    if (P/name).exists() and not (archive/name).exists():shutil.copy2(P/name,archive/name)
for name in ['inventory_plan.csv','simulation_trace.csv','simulation_weekly.csv']:shutil.copy2(U/name,P/name)
shutil.copy2(U/'inventory_plan.csv',P/'inventory_plan_candidates.csv')
result=json.loads((U/'result.json').read_text(encoding='utf-8'))
result['forecast_scores']=json.loads((U/'forecast_scores.json').read_text(encoding='utf-8'))
(P/'steps5_6_result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
shutil.copy2(U/'verification.json',P/'steps5_6_verification.json')
b=result['simulation']['baseline'];n=result['simulation']['proposed'];old=json.loads((archive/'steps5_6_result.json').read_text(encoding='utf-8'))['simulation']['proposed']
lines=['# Kết quả nâng cấp v2','', '| Chỉ số | Cơ sở | Đề xuất v1 | Đề xuất v2 |','|---|---:|---:|---:|']
for label,key,fmt in [('Tỷ lệ đáp ứng','fill_rate','.2%'),('Tỷ lệ tuần/SKU thiếu hàng','stockout_rate','.2%'),('Giá trị tồn bình quân (GBP)','average_inventory_value_gbp',',.2f'),('Số lượng không đáp ứng','lost_units',',.0f')]:
    lines.append(f'| {label} | {format(b[key],fmt)} | {format(old[key],fmt)} | {format(n[key],fmt)} |')
lines+=['',f"So với cơ sở: tỷ lệ đáp ứng thay đổi {(n['fill_rate']-b['fill_rate'])*100:+.2f} điểm phần trăm; tồn bình quân giảm {1-n['average_inventory_value_gbp']/b['average_inventory_value_gbp']:.2%}.",
        '',f"Cấu hình chọn trên validation: {result['selected_policy']}. Đã thử 28 cấu hình và có phương án giữ cơ sở. Đây là cấu hình tốt nhất trong tập ứng viên đã thử theo mục tiêu chọn, không phải chứng minh tối ưu toàn cục.",
        '', '## Sai số dự báo trên cùng lượng bán gốc','',
        '| Phương pháp | WAPE | RMSE |','|---|---:|---:|',
        *[f"| {name} | {m['wape']:.2%} | {m['rmse']:.2f} |" for name,m in result['forecast_scores'].items()],
        '', 'Dự báo chọn theo nhóm v2 và RF trực tiếp chưa tốt hơn MA4 bản cũ về WAPE trên kỳ test này. Cải thiện chỉ số tồn kho là kết quả của toàn bộ chính sách và hiệu chỉnh dự trữ, không chứng minh RF dự báo tốt hơn.',
        '', '## Phạm vi và giả định','',*['- '+a for a in result['assumptions']],
        '', '## Kiểm tra và nguồn kết quả','',
        '- Đã đối chiếu 15.600 dòng sổ, cân bằng tồn, thời điểm hàng về, cùng tồn đầu kỳ, ngân sách và sức chứa; kiểm tra phân bổ một phần và MOQ.',
        '- Đã tái tạo chính xác tỷ lệ đáp ứng chính sách cơ sở của v1. Các số liệu dự báo mới được so với lượng bán gốc trên cùng 7.800 mẫu; không so WAPE mục tiêu P99 với WAPE mục tiêu gốc.',
        '- Lưu mô hình trực tiếp trên HDFS /detai6/models/upgrade/rf_h1, rf_h2, rf_h3, rf_h5. Các mô hình được giữ cố định sau huấn luyện, chưa tái huấn luyện theo tuần.',
        '- Lựa chọn tham số dùng các mốc cuộn trong phần validation đã tách. Chính sách chỉ có sáu tuần validation; cần thêm giai đoạn độc lập trước khi khẳng định tổng quát.',
        '- Chi tiết ứng viên: upgrade/policy_trials.csv; dự báo: upgrade/forecasts.csv; hiệu chỉnh: upgrade/calibration.csv; kiểm tra: upgrade/verification.json.',
        '- Bản v1 được giữ tại output/upgrade/baseline_v1. Không sửa dữ liệu Raw/Clean và kết quả huấn luyện v1.',
        '- Nhiều nhóm vẫn chưa đạt mục tiêu phục vụ 85–98%. Việc giảm tồn ở mức đáp ứng tổng thể cao hơn không đồng nghĩa mọi nhóm đều cải thiện.',
        '', '## Kế hoạch tiếp theo','',f"Tuần lịch sử {result['forecast_week']}: {result['plan']['skus_allocated']} SKU được duyệt, {result['plan']['units_allocated']:,} đơn vị, {result['plan']['cost_gbp']:,.2f} GBP."]
(P/'KET_QUA_NANG_CAP.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
shutil.copy2(P/'KET_QUA_NANG_CAP.md',P/'KET_QUA_BUOC_5_6_7.md')
print('UPGRADE_PROMOTED')
