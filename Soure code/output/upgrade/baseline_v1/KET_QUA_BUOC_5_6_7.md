# Kết quả bước 5, 6 và 7

Đã tạo kế hoạch nhập cho 300 SKU, mô phỏng đối chứng 26 tuần lịch sử và chuẩn bị dữ liệu phục vụ dashboard.

| Chỉ số mô phỏng | Cơ sở | Đề xuất |
|---|---:|---:|
| Tỷ lệ đáp ứng | 76.61% | 74.79% |
| Tỷ lệ tuần/SKU thiếu hàng | 22.83% | 22.03% |
| Giá trị tồn bình quân (GBP) | 69,587.35 | 62,674.61 |
| Số lượng không đáp ứng | 230,909 | 248,928 |

Tồn bình quân giảm 9.93%, nhưng fill rate giảm 1.83 điểm phần trăm. Đây là đánh đổi, chưa đạt mục tiêu phục vụ cao của nhiều nhóm; không khẳng định phương án đề xuất tốt hơn toàn diện.

Kế hoạch tuần lịch sử 2011-12-05: 72 SKU được nhập, 33,863 đơn vị, chi phí giả định 44,042.23 GBP.

## Phạm vi và giả định

- Kho giả lập chỉ bao gồm 300 mã sản phẩm (SKU) đã chọn, chưa bao phủ toàn bộ 4.907 SKU.
- Tồn đầu kỳ ngày 06/06/2011 bằng lượng bán trung bình của hai tuần đầy đủ liền trước, làm tròn lên; hai chính sách được khởi tạo cùng một mức tồn.
- Lượng bán gốc (OriginalSales) là số lượng bán dương đã ghi nhận, được dùng để ước lượng nhu cầu. Dữ liệu không cho biết nhu cầu bị mất do hết hàng.
- Thời gian chờ hàng là một tuần: đơn đặt trước khi bán ở tuần t sẽ về trước khi bán ở tuần t+1. Nhu cầu không đáp ứng được tính là mất bán, không chuyển thành đơn chờ.
- Dự báo tuần t chỉ dùng dữ liệu của các tuần trước. Nhu cầu trong nhiều tuần được ước lượng bằng dự báo một tuần nhân với tổng chu kỳ kiểm tra và thời gian chờ hàng (T+L), giả định tốc độ bán không đổi.
- Chính sách đối chứng dùng trung bình trượt bốn tuần, kiểm tra hàng tuần, hệ số dự trữ z=1,65 và độ lệch chuẩn lượng bán của tám tuần gần nhất.
- Chính sách đề xuất dùng phương pháp dự báo được chọn ở bước 4; kiểm tra mỗi 1/2/4 tuần theo nhóm ABC, với mức dự trữ theo ABC–XYZ; dùng sai số RMSE trên tập chọn mô hình và cảnh báo khi chạm điểm đặt hàng lại (ROP).
- Hai chính sách áp dụng cùng ngân sách và sức chứa. Khi duyệt nhập, sức chứa được tính thận trọng bằng tồn hiện có cộng toàn bộ hàng đang về và đơn nhập mới.
- Phân bổ theo thứ tự ưu tiên: nhập đủ lượng Q của một SKU hoặc hoãn nhập; bỏ qua SKU không đủ nguồn lực và xét tiếp SKU khác. Lượng đặt tối thiểu (MOQ) là 1. Đây là giải thuật tham lam gần đúng cho bài toán ba lô.
- Mức phục vụ là mục tiêu đối chiếu, không được bảo đảm luôn đạt; kết quả hiển thị rõ những nhóm chưa đạt mục tiêu.
- Phép so sánh đồng thời thay đổi quy tắc đặt hàng và dự trữ, nên không tách riêng được tác động của mô hình học máy.
- Trạng thái dùng để lập kế hoạch lấy từ cuối mô phỏng chính sách đề xuất, cộng hàng nhận vào đầu tuần kế tiếp; đây là tồn kho giả lập trong lịch sử.

## Kiểm tra

Đã kiểm tra độc lập 15,600 dòng sổ mô phỏng: cân bằng tồn kho, thời điểm hàng về, cùng tồn đầu kỳ, số lượng nguyên/MOQ, ngân sách và sức chứa từng tuần. Chạy thêm trường hợp ngân sách=0, hết sức chứa và SKU lớn không vừa ngân sách nhưng SKU nhỏ còn vừa.

## Sử dụng

Dashboard: http://localhost:8501 . Đọc DuckDB từ output/warehouse.duckdb. Bấm bộ lọc không chạy lại Spark.
Điều chỉnh ngân sách/sức chứa tính lại kế hoạch trên toàn danh mục 300 SKU, rồi mới áp dụng bộ lọc hiển thị. Không thay đổi số liệu đối chứng lịch sử.
Lịch nhập T=1/2/4 tuần theo ABC, cảnh báo ROP, tồn an toàn từ RMSE validation. Dự báo nhiều tuần dùng ngoại suy phẳng từ dự báo một tuần; chưa có mô hình dự báo riêng từng chân trời.
Country chỉ dùng biểu đồ doanh số thị trường, không phân chia tồn kho giữa các quốc gia.
Trace chi tiết: output/simulation_trace.csv. Kế hoạch: output/inventory_plan.csv. Giữ nguyên dữ liệu thật và các kết quả bước 2–4.

Các chỉ tiêu và ngày là thử nghiệm lịch sử 2011, không phải tồn kho hay dự báo hiện tại năm 2026.
