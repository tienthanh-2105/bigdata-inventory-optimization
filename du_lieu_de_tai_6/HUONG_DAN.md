# Dữ liệu đề tài 6

Nguồn: ../online_retail_II.xlsx. Script prepare_dataset.py đọc cả hai sheet, chuẩn hóa Invoice thành InvoiceNo, Price thành UnitPrice, Customer ID thành CustomerID. Mã hóa đơn, SKU và khách hàng được giữ như chuỗi. Các cột Description, CustomerID được giữ lại dù không dùng cho dự báo.

1. 01_giao_dich_chuan_hoa.csv: giao dịch gốc, cột chuẩn hóa, có SourceSheet/SourceRow để tra lại Excel.
2. 02_giao_dich_sach.csv: giao dịch hợp lệ. Quantity được chặn tại P99 riêng từng SKU, ngưỡng chỉ học trên dữ liệu trước 01/06/2011. SKU mới sau mốc này giữ Quantity gốc. QuantityOriginal và RevenueOriginal giúp kiểm tra ảnh hưởng xử lý ngoại lệ. Revenue tính theo Quantity sau chặn.
3. giao_dich_bi_loai.csv: dòng bị loại và các lý do. Một dòng có thể có nhiều lý do. Không tự xóa giao dịch trùng vì nguồn không có khóa dòng duy nhất.
4. nguong_P99_theo_SKU.csv: ngưỡng theo phương pháp nearest rank, số giao dịch dùng học ngưỡng.
5. 03_ton_kho_gia_lap.csv: một kho giả định tại 01/06/2011, chỉ gồm SKU đã xuất hiện trước mốc này. Tồn đầu kỳ bằng trung bình lượng bán theo tuần trong 14 ngày trước, làm tròn lên. Lead time 7 ngày, OnOrder=0, MOQ=1. Giá nhập giả định bằng 60% đơn giá bán trung bình có trọng số trong lịch sử trước mốc.
6. 04_cau_hinh_mo_phong.json: ngân sách giả định 50.000 GBP mỗi kỳ kiểm tra, sức chứa bằng 150% tổng tồn đầu kỳ (tối thiểu 1.000 đơn vị). Đây là tham số kịch bản, không lấy từ doanh nghiệp thật. Có thể thay các giá trị này khi mô phỏng.

Country là quốc gia khách hàng. Warehouse_01 là mã kho giả lập, không phải suy ra từ Country. Mọi trường kho đều có IsSimulated=1. Dữ liệu nhân bản để benchmark chưa được tạo ở bước này.

| Kết quả | Số dòng |
|---|---:|
| Gốc | 1,067,371 |
| Sạch | 1,037,148 |
| Bị loại | 30,223 |
| Chặn Quantity | 6,959 |
| SKU sạch | 4,907 |
| SKU khởi tạo kho giả lập | 4,457 |

Các tệp dùng UTF-8 BOM. Cần nhập StockCode/InvoiceNo/CustomerID dưới dạng Text khi mở bằng Excel để giữ mã. Mở tệp CSV có hơn 1 triệu dòng bằng Spark/Python để đọc đủ dữ liệu.

Chạy lại: python prepare_dataset.py (cần openpyxl). Mọi đầu ra trong thư mục này được ghi lại khi chạy. Tệp Excel gốc dùng chỉ để đọc. Nếu thay mốc chia train/test, cần tính lại P99 từ giai đoạn huấn luyện mới. Bước này chưa tổng hợp tuần, huấn luyện mô hình hoặc mô phỏng hiệu quả đặt hàng.
