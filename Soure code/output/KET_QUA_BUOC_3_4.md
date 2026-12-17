# Kết quả bước 3 và 4

Đã xử lý 300 SKU, chọn theo dữ liệu huấn luyện và tối thiểu 26 tuần bán trong tập huấn luyện.
Tuần đầy đủ từ 2009-12-07 đến 2011-11-28. Tuần biên không đủ bảy ngày bị loại.

| Tập | Số mẫu SKU × tuần |
|---|---:|
| train | 15,869 |
| validation | 3,900 |
| test | 7,800 |

Huấn luyện trước 2011-03-07; validation từ mốc đó đến trước 2011-06-06; test từ 2011-06-06 trở đi.

| Tập | Mô hình | WAPE | RMSE (đơn vị/tuần) |
|---|---|---:|---:|
| validation | baseline | 56.95% | 127.95 |
| validation | random_forest | 58.15% | 123.56 |
| test | baseline | 50.57% | 112.49 |
| test | random_forest | 53.56% | 115.20 |

Mô hình được chọn theo WAPE validation: **baseline**. Không dùng test để chọn mô hình.

## Phương pháp và giới hạn

- Một mô hình Random Forest toàn cục, 40 cây, độ sâu tối đa 6, seed=42; mốc so sánh là trung bình trượt 4 tuần.
- Đặc trưng: lag 1/2/4 tuần; trung bình, độ lệch chuẩn và tỷ lệ tuần bán của 4/8 tuần trước; tháng, tuần trong năm, mùa cao điểm, giá lịch sử và ABC/XYZ.
- Các cửa sổ chỉ dùng tuần trước. Chọn SKU, giá lịch sử, ABC/XYZ và ngưỡng P99 được tính từ train. P99 được tính lại từ QuantityOriginal để sửa ảnh hưởng ngưỡng làm sạch trước đó.
- Mục tiêu chính là lượng bán dương đã chặn P99, dùng làm đại diện cho nhu cầu. Không đo được nhu cầu mất do hết hàng. Scores test_original_sales trong JSON cho biết thêm sai số khi so với lượng bán chưa chặn.
- Tuần không có giao dịch từ khi SKU xuất hiện được điền 0. Điều này giả định SKU vẫn được kinh doanh; nguồn không có trạng thái hết hàng/ngừng bán.
- Đánh giá cuộn một tuần: sau mỗi tuần được phép dùng lượng bán thực đã quan sát để dự báo tuần sau. Đây không phải dự báo đồng thời nhiều tuần.
- ABC/XYZ trong đặc trưng chỉ tính trên danh mục 300 SKU. Cần xây chính sách tồn kho riêng ở bước 5.

## Kết quả để dùng tiếp

- next_week_forecast.csv: 300 SKU, tuần lịch sử 2011-12-05. RF cuối được huấn luyện lại trên toàn bộ tuần đầy đủ sau đánh giá. Đây không phải dự báo nhu cầu hiện tại năm 2026.
- validation_errors_by_sku.csv: RMSE của mô hình được chọn, ước lượng từ validation để tham khảo tính tồn an toàn.
- test_predictions.csv và validation_predictions.csv: lượng bán và hai dự báo để vẽ biểu đồ và kiểm tra.
- feature_importance.csv: mức quan trọng đặc trưng RF, không phải quan hệ nhân quả.
- HDFS: /detai6/features/weekly_panel, /detai6/features/training_table, /detai6/models/rf_evaluation, /detai6/models/rf_final, /detai6/gold/forecast_backtest và /detai6/gold/next_week_forecast.

## Kiểm tra

Đã tính lại WAPE/RMSE độc lập từ CSV, đối chiếu đúng số mẫu, kiểm tra khóa SKU-tuần không trùng và dự báo tuần tiếp theo đủ SKU với giá trị không âm.
Chưa thực hiện chính sách nhập hàng, mô phỏng tồn kho hoặc dashboard. Chu kỳ nhập T=2/4 tuần cần bổ sung dự báo nhiều tuần ở bước 5.
