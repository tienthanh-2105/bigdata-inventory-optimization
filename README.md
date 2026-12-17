# Đề tài 6 — Tối ưu hóa hệ thống quản lý kho hàng

Dự án thử nghiệm xây dựng luồng dữ liệu phân tán với Hadoop HDFS và Apache Spark, dự báo nhu cầu theo SKU, mô phỏng chính sách bổ sung hàng và trình bày kết quả bằng Streamlit.

## Chạy dashboard trên máy thành viên

### Yêu cầu

- Windows 10/11, Docker Desktop đang chạy với WSL 2, Git và Git LFS.
- Khuyến nghị tối thiểu 8 GB RAM và khoảng 15 GB dung lượng trống để tải các Docker image và dữ liệu.
- Thành viên cần được chủ repo mời vào repo private trên GitHub trước khi clone.

### Clone và khởi động

Mở PowerShell:

```powershell
git lfs install
git clone https://github.com/tienthanh-2105/bigdata-inventory-optimization.git
Set-Location -LiteralPath '.\bigdata-inventory-optimization\Soure code'
docker compose --profile dashboard up --build -d
docker compose ps
```

Lần chạy đầu, Docker sẽ tải các image và dựng môi trường nên có thể mất thời gian. Mở dashboard tại <http://localhost:8501>. Giao diện HDFS là <http://localhost:9870>, Spark là <http://localhost:8080>.

Dashboard có sẵn kết quả đã được tạo từ dự án. Các volume HDFS trên máy clone là mới và trống. Muốn nạp dữ liệu vào HDFS và chạy lại các bước tính toán, sau khi cụm Docker đã lên hãy chạy lần lượt:

```powershell
.\ingest.ps1
.\train.ps1
.\upgrade.ps1
```

Các lệnh huấn luyện và nâng cấp chạy Spark trên cụm Docker. Lần nạp đầu đọc hai CSV Raw/Clean trong `du_lieu_de_tai_6` và ghi Parquet vào HDFS. Để tắt các container, chạy `docker compose --profile dashboard down`. Lệnh này giữ lại volume HDFS.

## Bố cục repo

- `Soure code/compose.yaml`: cụm HDFS, Spark và dashboard.
- `Soure code/dashboard/`: ứng dụng Streamlit.
- `Soure code/jobs/`: nạp dữ liệu, dự báo, mô phỏng kho, kiểm định và phục vụ dashboard.
- `Soure code/output/warehouse.duckdb`: dữ liệu dashboard đã dựng sẵn.
- `Soure code/output/wheels/`: gói NumPy/SciPy Linux dùng để dựng Spark image.
- `du_lieu_de_tai_6/`: CSV giao dịch đã chuẩn hóa/làm sạch cùng cấu hình mô phỏng.

Các file CSV dữ liệu và wheel lớn được lưu bằng Git LFS. Cài Git LFS trước khi clone để Git tự tải nội dung thật thay cho file tham chiếu. Repo không chứa Docker image hay volume HDFS vì chúng được tạo trên máy từng thành viên.

## Nguồn dữ liệu

Dữ liệu gốc Online Retail II của Daqing Chen được lấy từ [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/502/online+retail+ii), DOI [10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D). UCI cấp phép bộ dữ liệu theo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Các file Raw/Clean trong repo là bản đã biến đổi cho mục đích học tập.

## Phạm vi và lưu ý

- Dữ liệu giao dịch thuộc giai đoạn 2009–2011. Dashboard và kết quả là thử nghiệm hồi cứu, không phải số liệu kho hiện tại.
- Tồn kho đầu kỳ, lead time, ngân sách và sức chứa được mô phỏng do bộ dữ liệu gốc chỉ có giao dịch bán hàng.
- Benchmark nhân bản logic dữ liệu để đo tải ETL, không xem bản nhân bản là dữ liệu kinh doanh.
- Đây là cụm nhiều container trên cùng một máy, không phải cụm nhiều máy vật lý.
- Kết quả đối chứng, giới hạn và giả định được ghi trong `Soure code/output/KET_QUA_NANG_CAP.md` và `Soure code/output/KET_QUA_BENCHMARK.md`.
