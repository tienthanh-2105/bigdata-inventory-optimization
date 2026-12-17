# Kết quả bước 2 — Dựng HDFS và Spark

Đã thực hiện trên Docker Desktop của máy người dùng. Compose project: `detai6`.

## Cụm đang chạy

| Thành phần | Số lượng | Phiên bản / thiết lập |
|---|---:|---|
| HDFS NameNode | 1 | Hadoop 3.4.3 |
| HDFS DataNode | 3 | Đã xác nhận cả ba Live |
| Spark master | 1 | Spark 4.0.5 |
| Spark worker | 2 | Mỗi worker 1 core, bộ nhớ executor 1 GiB |
| Spark client | 1 | Gửi spark-submit vào master |

Spark master xác nhận hai worker ALIVE; log job xác nhận hai executor RUNNING, mỗi executor trên một worker. Đây là cụm nhiều container trên cùng một máy vật lý, không phải nhiều máy chủ vật lý.

## Dữ liệu đã lưu

| Tầng | HDFS | Số dòng đọc lại |
|---|---|---:|
| Raw | /detai6/raw/transactions | 1.067.371 |
| Clean | /detai6/clean/transactions | 1.037.148 |

Cả hai là Parquet nén Snappy. Clean có 25 phân vùng Year/Month và 4.907 SKU. Các trường mã định danh là String, Quantity là số nguyên dài, đơn giá/doanh thu là Decimal, InvoiceDate là Timestamp. Không phát hiện Quantity/UnitPrice không dương hoặc trường số/ngày bắt buộc bị null sau đọc lại. Raw giữ dữ liệu đã chuẩn hóa từ Excel; làm sạch đã được thực hiện ở bước 1 bằng Python, chưa phải job làm sạch bằng Spark.

Job nạp thành công: `app-20261215145000-0001`. Số liệu và schema được lưu ở `output/step2_result.json` và `output/ingest.log`.

## Kiểm tra lưu trữ

- `hdfs fsck /detai6`: HEALTHY.
- 3 DataNode, 156 block dữ liệu, 158 tệp gồm cả _SUCCESS.
- 52.630.543 byte nội dung HDFS (chưa nhân replication).
- Replication bình quân: 2.0; thiếu block=0, block hỏng=0, thiếu replica=0.
- Dữ liệu được giữ trong các Docker volume riêng của NameNode và DataNode.

Đã khởi động lại NameNode và cả ba DataNode. Job Spark mới `app-20261215145250-0002` đọc lại đúng 1.067.371 dòng Raw và 1.037.148 dòng Clean. Bằng chứng: `output/persistence_check.json` và `output/verify_hdfs.log`.

## Mở hệ thống

- HDFS: http://localhost:9870 . Vào Utilities → Browse the file system, mở `/detai6`.
- Spark: http://localhost:8080 . Xem hai worker và các job trong Completed Applications.
- Worker 1: http://localhost:8081 . Worker 2: http://localhost:8082 .

Cụm được để chạy sau khi hoàn thành. Khi không dùng, mở terminal ở thư mục này và chạy `docker compose stop`. Để mở lại, bật Docker Desktop rồi chạy `docker compose up -d`. Không cần nạp lại dữ liệu nếu giữ nguyên volume. Xem HUONG_DAN.md để biết các lệnh kiểm tra và cách chủ động chạy lại job.

## Bước tiếp theo

Tạo bảng SKU × tuần và các đặc trưng từ `/detai6/clean/transactions`. Chưa huấn luyện dự báo, tạo dashboard hoặc đo speedup ở bước 2.
