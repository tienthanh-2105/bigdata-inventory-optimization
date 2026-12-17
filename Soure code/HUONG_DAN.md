# Bước 2: HDFS và Spark trên Docker Desktop

## Bản nâng cấp v2 đang sử dụng

Kết quả hiện tại nằm ở `output/KET_QUA_NANG_CAP.md`. Bản v1 đã lưu trong `output/upgrade/baseline_v1`. Dùng `.\upgrade.ps1` để tính lại v2. Lệnh `.\inventory.ps1` sẽ tự chuyển sang quy trình v2 khi có bản nâng cấp đã kiểm tra, tránh ghi nhầm kết quả v1 lên dashboard.

V2 chọn dự báo theo nhóm và chân trời 1/2/3/5 tuần; thử RF trực tiếp với 40 cây/độ sâu 6 và 60 cây/độ sâu 8 cho chân trời một tuần, sau đó dùng cấu hình RF được chọn để huấn luyện các chân trời khác. Các mốc dự báo trong validation chọn giữa MA4, MA8, mùa vụ 52 tuần và RF. Nhiều tuần dùng dự báo cộng dồn trực tiếp hoặc đệ quy thay vì nhân một số dự báo cho mọi tuần. Sai số dự trữ được tính trên lượng bán gốc và chân trời cộng dồn tương ứng.

Từ 25/04 đến 30/05/2011, thử 28 tổ hợp chu kỳ và hệ số dự trữ; chọn phương án tồn thấp nhất trong các phương án có tỷ lệ đáp ứng không thấp hơn cơ sở, bao gồm phương án giữ cơ sở. Kỳ test 06/06–28/11/2011 đã được xem ở v1 nên chỉ là đánh giá lại hồi cứu. Mức cải thiện tồn kho không chứng minh RF dự báo tốt hơn; bảng sai số trên dashboard so cùng lượng bán gốc.

Đo hiệu năng: `.\benchmark.ps1`, không chạy đồng thời job Spark khác. Script dùng luồng riêng nhân bản logic 10 lần với WarehouseID giả, tổng hợp cùng dữ liệu trên 1/2/3 worker, lặp ba lần mỗi cấu hình sau warm-up. Không ghi dữ liệu nhân bản vào luồng nghiệp vụ. Sau đo, script dừng worker thứ ba và khôi phục hai worker mặc định. Phép đo chỉ đánh giá tổng hợp ETL, chưa đo tạo đặc trưng hoặc huấn luyện RF; cùng một máy vật lý nên không suy rộng thành hiệu năng cụm nhiều máy.

## Hệ thống đã có bước 5–7

Mở Docker Desktop rồi chạy `MO_HE_THONG.ps1` ở thư mục này để bật cả HDFS, Spark và dashboard. Hoặc chạy lệnh `docker compose --profile dashboard up -d --no-build`. Dashboard ở http://localhost:8501 . Khi không dùng, dừng bằng `docker compose --profile dashboard stop`.

Các kết quả: `output/KET_QUA_BUOC_5_6_7.md`, `output/inventory_plan.csv`, `output/simulation_trace.csv`, `output/simulation_weekly.csv`, `output/steps5_6_result.json`. DuckDB phục vụ giao diện là `output/warehouse.duckdb`; các bảng Gold tương ứng cũng đã lưu trên HDFS. Toàn bộ bước này chỉ dùng 300 SKU đã có dự báo, không tuyên bố phủ cả kho 4.907 SKU.

Chạy lại mô phỏng và đồng bộ sau khi có kết quả bước 3–4: `.\inventory.ps1`. Script sẽ ghi đè các đầu ra bước 5–7 trong dự án, giữ Raw/Clean và mô hình dự báo. Cấu hình đầu vào nằm ở `../du_lieu_de_tai_6/04_cau_hinh_mo_phong.json`. Các bảng kho cũ tại 01/06/2011 không được dùng trực tiếp cho test bắt đầu 06/06/2011; tồn đầu kỳ cho 300 SKU được khởi tạo lại từ đúng hai tuần đầy đủ trước mốc test, áp dụng như nhau cho cả hai chính sách.

Dashboard có bốn tab: kế hoạch nhập, dự báo, mô phỏng đối chứng, dữ liệu/giả định. Bộ lọc chỉ đổi phần hiển thị, còn ngân sách/sức chứa tính lại kế hoạch toàn danh mục trước khi lọc. Trên tab mô phỏng, kết quả được giữ theo kịch bản đã chạy, không thay đổi khi điều chỉnh ngân sách của kế hoạch sắp tới. Mục tiêu phục vụ là mục tiêu để đối chiếu, không bảo đảm tự động đạt 85–98%.

Để dựng lại image dashboard: `docker compose --profile dashboard build dashboard`. Các phiên bản chính nằm ở requirements.dashboard.txt và Dockerfile.dashboard. Đã kiểm tra ngân sách bằng 0, khôi phục ngân sách, SKU không có kết quả và bỏ chọn tất cả nhóm; xem `output/dashboard_test.json`. Không cần cài Python/Streamlit trên Windows.

## Bổ sung sau bước 3–4

Spark hiện dùng image `detai6-spark-ml:4.0.5`, dựa trên Spark 4.0.5 và có NumPy/SciPy. Dockerfile.spark kiểm tra import thư viện trong quá trình build. Hai wheel Linux đã kiểm tra SHA256 nằm ở output/wheels; cần giữ chúng nếu muốn dựng lại image bằng `docker compose build spark-client`. Nếu chép sang máy khác, chép cả thư mục cấu hình và output/wheels. Script jobs/download_ml_wheels.py có thể tải lại các wheel cho môi trường Linux x86_64/Python 3.10 này.

Chạy lại bước 3–4 bằng `.\train.ps1`. Script ghi đè các đầu ra mô hình/đặc trưng riêng của bước 3–4, giữ nguyên Raw/Clean. Kết quả: `output/KET_QUA_BUOC_3_4.md`, `output/steps3_4_result.json`, các CSV dự báo và sai số trong output. Baseline hiện được chọn vì có WAPE validation tốt hơn RF; không mặc định RF phải tốt hơn. Toàn bộ dự báo là thử nghiệm lịch sử trên dữ liệu 2009–2011.

Thư mục cấu hình và mã nguồn: thư mục `Soure code` trong bản clone này.
Dữ liệu đầu vào: `../du_lieu_de_tai_6` (gắn vào container ở chế độ chỉ đọc).

## Thành phần

- Hadoop 3.4.3: một NameNode và ba DataNode. HDFS replication=2, block=16 MiB để có thể quan sát các block của tập thử nghiệm nhỏ trên nhiều DataNode.
- Spark 4.0.5: một master, hai worker (mỗi worker một core/1 GiB executor memory) và một client để gửi job.
- Đây là cụm nhiều container trên cùng một máy vật lý, phục vụ demo kiến trúc phân tán. Hai worker chia sẻ CPU, RAM và đĩa của máy.
- Cấu hình dùng cho demo cục bộ, cổng giao diện chỉ mở trên localhost. HDFS không bật xác thực và quyền truy cập tệp.

## Mở lại sau khi khởi động máy

Mở Docker Desktop, chờ engine hoạt động. Mở PowerShell hoặc terminal Docker Desktop và chạy:

```powershell
cd '<thu-muc-clone>\Soure code'
docker compose up -d
docker compose ps
```

## Các giao diện

- HDFS NameNode: http://localhost:9870 (xem Live Nodes và Utilities → Browse the file system).
- Spark master: http://localhost:8080 (xem Workers và Completed Applications).
- Spark worker 1: http://localhost:8081.
- Spark worker 2: http://localhost:8082.

## Nạp CSV thành Parquet trên HDFS

Job đọc hai CSV theo schema rõ ràng, giữ mã định danh dạng String; Raw giữ các giá trị chuyển đổi từ Excel, Clean ép kiểu số/ngày và phân vùng Year/Month. Cả hai dùng Parquet nén Snappy. CSV có mô tả nhiều dòng được đọc với multiLine=true. Dữ liệu được phân phối lại thành sáu partition trước khi ghi. Nguồn CSV phải được gắn cho các worker, không chỉ client.

Lần đầu chạy:

```powershell
.\ingest.ps1
```

Lệnh tương đương nếu PowerShell không cho chạy script:

```powershell
docker compose exec -T spark-client /opt/spark/bin/spark-submit --master spark://spark-master:7077 --conf spark.driver.host=spark-client --conf spark.driver.bindAddress=0.0.0.0 --executor-memory 1g --total-executor-cores 2 /app/jobs/ingest.py
```

Nếu đã có dữ liệu, job mặc định dừng để tránh ghi đè. Khi cần chủ động thay toàn bộ Raw/Clean bằng dữ liệu đầu vào hiện tại, thêm `--overwrite` ở cuối lệnh hoặc chạy `.\ingest.ps1 --overwrite`.

Đường dẫn:

- `hdfs://namenode:8020/detai6/raw/transactions`
- `hdfs://namenode:8020/detai6/clean/transactions`

Job đọc lại Parquet trên HDFS và kiểm tra số dòng dựa vào `ket_qua_xu_ly.json`, số SKU, trường ngày/số hợp lệ. Kết quả nằm trong `output/step2_result.json`.

## Kiểm tra thủ công

```powershell
docker compose exec -T namenode hdfs dfsadmin -report
docker compose exec -T namenode hdfs dfs -ls /detai6
docker compose exec -T namenode hdfs dfs -du -h /detai6
docker compose exec -T namenode hdfs fsck /detai6 -files -blocks -locations
```

Kết quả cần có: ba DataNode sống, các tệp Parquet, báo cáo fsck HEALTHY và job Spark hoàn tất. Số dòng dự kiến: Raw=1.067.371, Clean=1.037.148.

## Dừng khi không sử dụng

```powershell
docker compose stop
```

Mở lại bằng `docker compose up -d`. Giữ các volume `detai6_namenode_data` và `detai6_datanode*_data`. Lệnh `docker compose down -v` xóa dữ liệu HDFS, vì vậy chỉ sử dụng khi muốn chủ động khởi tạo lại toàn bộ.

## Phạm vi đã cấu hình

Bước này chỉ lưu trữ và kiểm tra dữ liệu. Dữ liệu Clean đã được xử lý ở bước 1 bằng Python; job hiện tại không phải bằng chứng ETL làm sạch bằng Spark. Bước tiếp theo mới tạo bảng SKU × tuần và đặc trưng. Chưa huấn luyện Random Forest, tính kế hoạch nhập hàng hoặc đo speedup.

Nguồn cấu hình: https://hub.docker.com/r/apache/hadoop và https://hub.docker.com/_/spark .
