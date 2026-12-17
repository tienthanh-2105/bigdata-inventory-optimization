# Benchmark tổng hợp Spark

Tổng hợp 10,371,480 dòng logic (giao dịch Clean × 10 mã kho giả). Mỗi cấu hình ba lần, lấy trung vị sau một lần làm nóng 1×.

| Worker | Trung vị (giây) | Speedup so với 1 worker |
|---:|---:|---:|
| 1 | 8.960 | 1.000× |
| 2 | 7.104 | 1.261× |
| 3 | 5.403 | 1.658× |

Tất cả lần chạy có cùng số nhóm và tổng số lượng/doanh số. Speedup = thời gian 1 worker chia thời gian cấu hình đang xét.

## Giới hạn

- Cùng một máy vật lý, chia sẻ CPU/RAM/đĩa. Đo tác vụ tổng hợp ETL, không đo huấn luyện RF hoặc tạo đặc trưng.
- Thời gian không bao gồm khởi động Spark. Dữ liệu được nhân bản logic trong query, không ghi một bản 10× ra HDFS.
- Thứ tự cấu hình 2,1,3; chưa lặp hoán đổi thứ tự độc lập. Cache hệ điều hành và tác vụ nền vẫn có thể ảnh hưởng.
- Đây là bằng chứng thực nghiệm cục bộ, không bảo đảm thêm worker luôn nhanh hơn hoặc đạt cùng speedup trên cụm nhiều máy.
- Worker thứ ba được dừng sau đo, cụm được khôi phục hai worker mặc định.
