"""Independently reconcile exported metrics and produce a report."""
import csv,json,math
from pathlib import Path

p=Path('/app/output')
r=json.loads((p/'steps3_4_result.json').read_text())
for split in ('validation','test'):
    with (p/f'{split}_predictions.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    assert len(rows)==r['rows'][split]
    assert len({(x['StockCode'],x['Week']) for x in rows})==len(rows)
    for model,col in [('baseline','Baseline'),('random_forest','RF')]:
        actual=sum(float(x['Demand']) for x in rows)
        wape=sum(abs(float(x[col])-float(x['Demand'])) for x in rows)/actual
        rmse=math.sqrt(sum((float(x[col])-float(x['Demand']))**2 for x in rows)/len(rows))
        assert math.isclose(wape,r['scores'][split][model]['wape'],rel_tol=1e-8)
        assert math.isclose(rmse,r['scores'][split][model]['rmse'],rel_tol=1e-8)
with (p/'next_week_forecast.csv').open(encoding='utf-8-sig',newline='') as f:future=list(csv.DictReader(f))
assert len(future)==r['modeled_skus']
assert len({x['StockCode'] for x in future})==len(future)
assert all(float(x['SelectedForecast'])>=0 for x in future)
lines=['# Kết quả bước 3 và 4','',
       f"Đã xử lý {r['modeled_skus']} SKU, chọn theo dữ liệu huấn luyện và tối thiểu 26 tuần bán trong tập huấn luyện.",
       f"Tuần đầy đủ từ {r['complete_week_start']} đến {r['last_complete_week']}. Tuần biên không đủ bảy ngày bị loại.",
       '', '| Tập | Số mẫu SKU × tuần |','|---|---:|',
       *[f'| {k} | {v:,} |' for k,v in r['rows'].items()],
       '',f"Huấn luyện trước {r['train_before']}; validation từ mốc đó đến trước {r['test_from']}; test từ {r['test_from']} trở đi.",
       '', '| Tập | Mô hình | WAPE | RMSE (đơn vị/tuần) |','|---|---|---:|---:|']
for split in ('validation','test'):
    for model in ('baseline','random_forest'):
        m=r['scores'][split][model];lines.append(f"| {split} | {model} | {m['wape']:.2%} | {m['rmse']:.2f} |")
lines += ['',f"Mô hình được chọn theo WAPE validation: **{r['selected_method']}**. Không dùng test để chọn mô hình.",
          '', '## Phương pháp và giới hạn','',
          '- Một mô hình Random Forest toàn cục, 40 cây, độ sâu tối đa 6, seed=42; mốc so sánh là trung bình trượt 4 tuần.',
          '- Đặc trưng: lag 1/2/4 tuần; trung bình, độ lệch chuẩn và tỷ lệ tuần bán của 4/8 tuần trước; tháng, tuần trong năm, mùa cao điểm, giá lịch sử và ABC/XYZ.',
          '- Các cửa sổ chỉ dùng tuần trước. Chọn SKU, giá lịch sử, ABC/XYZ và ngưỡng P99 được tính từ train. P99 được tính lại từ QuantityOriginal để sửa ảnh hưởng ngưỡng làm sạch trước đó.',
          '- Mục tiêu chính là lượng bán dương đã chặn P99, dùng làm đại diện cho nhu cầu. Không đo được nhu cầu mất do hết hàng. Scores test_original_sales trong JSON cho biết thêm sai số khi so với lượng bán chưa chặn.',
          '- Tuần không có giao dịch từ khi SKU xuất hiện được điền 0. Điều này giả định SKU vẫn được kinh doanh; nguồn không có trạng thái hết hàng/ngừng bán.',
          '- Đánh giá cuộn một tuần: sau mỗi tuần được phép dùng lượng bán thực đã quan sát để dự báo tuần sau. Đây không phải dự báo đồng thời nhiều tuần.',
          '- ABC/XYZ trong đặc trưng chỉ tính trên danh mục 300 SKU. Cần xây chính sách tồn kho riêng ở bước 5.',
          '', '## Kết quả để dùng tiếp','',
          f"- next_week_forecast.csv: {len(future)} SKU, tuần lịch sử {r['forecast_week']}. RF cuối được huấn luyện lại trên toàn bộ tuần đầy đủ sau đánh giá. Đây không phải dự báo nhu cầu hiện tại năm 2026.",
          '- validation_errors_by_sku.csv: RMSE của mô hình được chọn, ước lượng từ validation để tham khảo tính tồn an toàn.',
          '- test_predictions.csv và validation_predictions.csv: lượng bán và hai dự báo để vẽ biểu đồ và kiểm tra.',
          '- feature_importance.csv: mức quan trọng đặc trưng RF, không phải quan hệ nhân quả.',
          '- HDFS: /detai6/features/weekly_panel, /detai6/features/training_table, /detai6/models/rf_evaluation, /detai6/models/rf_final, /detai6/gold/forecast_backtest và /detai6/gold/next_week_forecast.',
          '', '## Kiểm tra','',
          'Đã tính lại WAPE/RMSE độc lập từ CSV, đối chiếu đúng số mẫu, kiểm tra khóa SKU-tuần không trùng và dự báo tuần tiếp theo đủ SKU với giá trị không âm.',
          'Chưa thực hiện chính sách nhập hàng, mô phỏng tồn kho hoặc dashboard. Chu kỳ nhập T=2/4 tuần cần bổ sung dự báo nhiều tuần ở bước 5.']
(p/'KET_QUA_BUOC_3_4.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
(p/'steps3_4_verification.json').write_text(json.dumps({'status':'passed','independent_csv_metrics':True,'forecast_skus':len(future)},indent=2))
print('VERIFIED',r['selected_method'],r['scores']['test'])
