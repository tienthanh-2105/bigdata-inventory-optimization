# Kết quả nâng cấp v2

| Chỉ số | Cơ sở | Đề xuất v1 | Đề xuất v2 |
|---|---:|---:|---:|
| Tỷ lệ đáp ứng | 76.61% | 74.79% | 77.17% |
| Tỷ lệ tuần/SKU thiếu hàng | 22.83% | 22.03% | 21.60% |
| Giá trị tồn bình quân (GBP) | 69,587.35 | 62,674.61 | 63,399.95 |
| Số lượng không đáp ứng | 230,909 | 248,928 | 225,434 |

So với cơ sở: tỷ lệ đáp ứng thay đổi +0.55 điểm phần trăm; tồn bình quân giảm 8.89%.

Cấu hình chọn trên validation: {'mode': 'upgraded', 'reviews': [1, 1, 1], 'scale': 0.5}. Đã thử 28 cấu hình và có phương án giữ cơ sở. Đây là cấu hình tốt nhất trong tập ứng viên đã thử theo mục tiêu chọn, không phải chứng minh tối ưu toàn cục.

## Sai số dự báo trên cùng lượng bán gốc

| Phương pháp | WAPE | RMSE |
|---|---:|---:|
| MA4 bản cũ | 55.40% | 166.76 |
| RF trực tiếp – lượng bán gốc | 66.06% | 174.44 |
| Chọn theo nhóm – v2 | 59.11% | 168.82 |

Dự báo chọn theo nhóm v2 và RF trực tiếp chưa tốt hơn MA4 bản cũ về WAPE trên kỳ test này. Cải thiện chỉ số tồn kho là kết quả của toàn bộ chính sách và hiệu chỉnh dự trữ, không chứng minh RF dự báo tốt hơn.

## Phạm vi và giả định

- Kịch bản giả lập cho 300 SKU, dùng lượng bán gốc làm đại diện nhu cầu; không biết nhu cầu mất do kho thực tế hết hàng.
- Dự báo được chọn theo nhóm ABC–XYZ và chân trời 1/2/3/5 tuần, so sánh MA4, MA8, mùa vụ 52 tuần và Random Forest dự báo cộng dồn trực tiếp.
- Chỉ dùng dữ liệu trước 07/03/2011 để huấn luyện. Phần validation trước 25/04/2011 chọn dự báo và hiệu chỉnh sai số theo lượng bán gốc.
- Giai đoạn 25/04–30/05/2011 chọn chu kỳ nhập và hệ số dự trữ: ưu tiên tỷ lệ đáp ứng không thấp hơn cơ sở, sau đó giảm tồn bình quân; có phương án giữ chính sách cơ sở nếu chưa cải thiện.
- Kỳ kiểm định 06/06–28/11/2011 đã được xem ở bản trước. Kết quả lần này là đánh giá lại hồi cứu, chưa phải kiểm chứng trên dữ liệu mới chưa từng xem.
- Hai chính sách có cùng tồn đầu kỳ, ngân sách và sức chứa; hàng đặt trước bán tuần t về trước bán tuần t+1. Nhu cầu không phục vụ được tính là mất bán.
- Chính sách nâng cấp cho nhập một phần theo thứ tự ưu tiên khi thiếu nguồn lực, tuân thủ MOQ; dự trữ dùng sai số cộng dồn đúng chân trời và đúng lượng bán gốc.
- Dự báo cộng dồn được điều chỉnh không giảm khi chân trời tăng. Phương pháp trung bình trượt dự báo nhiều bước theo cách đệ quy; không mặc định nhân một dự báo tuần cho mọi chân trời.
- Mức phục vụ theo ABC–XYZ là mục tiêu đối chiếu, không được bảo đảm khi nguồn lực thiếu. Phép so sánh thay đổi cả dự báo và chính sách, không tách riêng tác động từng thành phần.
- Đây là kịch bản lịch sử năm 2011, không phải tồn kho hoặc dự báo hiện tại. Country là quốc gia khách hàng, không phải kho.

## Kiểm tra và nguồn kết quả

- Đã đối chiếu 15.600 dòng sổ, cân bằng tồn, thời điểm hàng về, cùng tồn đầu kỳ, ngân sách và sức chứa; kiểm tra phân bổ một phần và MOQ.
- Đã tái tạo chính xác tỷ lệ đáp ứng chính sách cơ sở của v1. Các số liệu dự báo mới được so với lượng bán gốc trên cùng 7.800 mẫu; không so WAPE mục tiêu P99 với WAPE mục tiêu gốc.
- Lưu mô hình trực tiếp trên HDFS /detai6/models/upgrade/rf_h1, rf_h2, rf_h3, rf_h5. Các mô hình được giữ cố định sau huấn luyện, chưa tái huấn luyện theo tuần.
- Lựa chọn tham số dùng các mốc cuộn trong phần validation đã tách. Chính sách chỉ có sáu tuần validation; cần thêm giai đoạn độc lập trước khi khẳng định tổng quát.
- Chi tiết ứng viên: upgrade/policy_trials.csv; dự báo: upgrade/forecasts.csv; hiệu chỉnh: upgrade/calibration.csv; kiểm tra: upgrade/verification.json.
- Bản v1 được giữ tại output/upgrade/baseline_v1. Không sửa dữ liệu Raw/Clean và kết quả huấn luyện v1.
- Nhiều nhóm vẫn chưa đạt mục tiêu phục vụ 85–98%. Việc giảm tồn ở mức đáp ứng tổng thể cao hơn không đồng nghĩa mọi nhóm đều cải thiện.

## Kế hoạch tiếp theo

Tuần lịch sử 2011-12-05: 78 SKU được duyệt, 35,607 đơn vị, 47,175.09 GBP.
