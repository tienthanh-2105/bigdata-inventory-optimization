"""Normalize and clean Online Retail II; create explicitly simulated warehouse inputs.

Run: python prepare_dataset.py
Dependency: openpyxl (reading only). Outputs are UTF-8 BOM CSV for Excel/Spark.
"""
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / 'online_retail_II.xlsx'
CUTOFF = datetime(2011, 6, 1)
BLACKLIST = {'POST', 'DOT', 'M', 'BANK CHARGES', 'D', 'S', 'C2', 'AMAZONFEE'}
FIELDS = ['InvoiceNo', 'StockCode', 'Description', 'Quantity', 'InvoiceDate',
          'UnitPrice', 'CustomerID', 'Country', 'SourceSheet', 'SourceRow']
ALIASES = {'invoice': 'InvoiceNo', 'invoiceno': 'InvoiceNo', 'stockcode': 'StockCode',
           'description': 'Description', 'quantity': 'Quantity', 'invoicedate': 'InvoiceDate',
           'price': 'UnitPrice', 'unitprice': 'UnitPrice', 'customer id': 'CustomerID',
           'customerid': 'CustomerID', 'country': 'Country'}


def writer(path, fields):
    f = path.open('w', encoding='utf-8-sig', newline='')
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    return f, w


def validate(row):
    reasons = []
    for col in ('InvoiceNo', 'StockCode'):
        if not row[col].strip():
            reasons.append('missing_' + col)
    if row['InvoiceNo'].upper().startswith('C'):
        reasons.append('cancelled_invoice')
    if row['StockCode'].upper() in BLACKLIST:
        reasons.append('non_product_code')
    try:
        q = float(row['Quantity'])
        if not math.isfinite(q) or not q.is_integer():
            raise ValueError
        q = int(q)
        if q <= 0:
            reasons.append('non_positive_quantity')
    except (ValueError, TypeError, OverflowError):
        q = None
        reasons.append('invalid_quantity')
    try:
        price = float(row['UnitPrice'])
        if not math.isfinite(price):
            raise ValueError
        if price <= 0:
            reasons.append('non_positive_price')
    except (ValueError, TypeError):
        price = None
        reasons.append('invalid_price')
    try:
        dt = datetime.fromisoformat(row['InvoiceDate'])
    except ValueError:
        dt = None
        reasons.append('invalid_date')
    return reasons, q, price, dt


def main():
    source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    print('Reading both Excel sheets and normalizing columns...', flush=True)
    book = load_workbook(SOURCE, read_only=True, data_only=True)
    counts = Counter()
    rule_hits = Counter()
    train_q = defaultdict(list)
    sheets = {}
    raw_f, raw_w = writer(ROOT / '01_giao_dich_chuan_hoa.csv', FIELDS)
    try:
        for sheet in book.worksheets:
            rows = sheet.iter_rows(values_only=True)
            header = next(rows)
            mapping = {i: ALIASES[str(v).strip().lower()] for i, v in enumerate(header)
                       if v is not None and str(v).strip().lower() in ALIASES}
            assert {'InvoiceNo', 'StockCode', 'Quantity', 'InvoiceDate', 'UnitPrice', 'Country'} <= set(mapping.values())
            n = 0
            for source_row, values in enumerate(rows, start=2):
                record = {name: '' for name in FIELDS}
                for i, name in mapping.items():
                    value = values[i]
                    if isinstance(value, datetime):
                        value = value.isoformat(sep=' ')
                    elif name in ('InvoiceNo', 'CustomerID') and isinstance(value, (float, int)):
                        value = str(int(value)) if float(value).is_integer() else str(value)
                    record[name] = '' if value is None else str(value).strip()
                record.update(SourceSheet=sheet.title, SourceRow=source_row)
                raw_w.writerow(record)
                reasons, q, price, dt = validate(record)
                counts['raw_rows'] += 1
                rule_hits.update(reasons)
                if reasons:
                    counts['rejected_rows'] += 1
                elif dt < CUTOFF:
                    train_q[record['StockCode']].append(q)
                n += 1
            sheets[sheet.title] = n
    finally:
        raw_f.close()
        book.close()
    caps = {sku: sorted(values)[math.ceil(.99 * len(values)) - 1] for sku, values in train_q.items()}
    cap_f, cap_w = writer(ROOT / 'nguong_P99_theo_SKU.csv', ['StockCode', 'TrainingRows', 'QuantityP99', 'FitBefore'])
    with cap_f:
        for sku in sorted(caps):
            cap_w.writerow(dict(StockCode=sku, TrainingRows=len(train_q[sku]),
                                QuantityP99=caps[sku], FitBefore=CUTOFF.date().isoformat()))
    del train_q
    print('Cleaning transactions and capping outliers...', flush=True)
    extra = ['QuantityOriginal', 'RevenueOriginal', 'Revenue', 'WasWinsorized']
    clean_f, clean_w = writer(ROOT / '02_giao_dich_sach.csv', FIELDS + extra)
    reject_f, reject_w = writer(ROOT / 'giao_dich_bi_loai.csv', FIELDS + ['RejectReasons'])
    countries = set()
    skus = set()
    historical_skus = set()
    recent_demand = Counter()
    hist_units = Counter()
    hist_value = Counter()
    with (ROOT / '01_giao_dich_chuan_hoa.csv').open(encoding='utf-8-sig', newline='') as f, clean_f, reject_f:
        for row in csv.DictReader(f):
            reasons, q, price, dt = validate(row)
            if reasons:
                reject_w.writerow({**row, 'RejectReasons': ';'.join(reasons)})
                continue
            new_q = min(q, caps.get(row['StockCode'], q))
            changed = new_q != q
            clean_w.writerow({**row, 'Quantity': new_q, 'QuantityOriginal': q,
                              'RevenueOriginal': f'{q * price:.4f}', 'Revenue': f'{new_q * price:.4f}',
                              'WasWinsorized': int(changed)})
            counts['clean_rows'] += 1
            counts['winsorized_rows'] += int(changed)
            skus.add(row['StockCode'])
            countries.add(row['Country'])
            if dt < CUTOFF:
                sku = row['StockCode']
                historical_skus.add(sku)
                hist_units[sku] += new_q
                hist_value[sku] += new_q * price
                if dt >= CUTOFF - timedelta(days=14):
                    recent_demand[sku] += new_q
    print('Generating simulated stock and scenario assumptions...', flush=True)
    sf, sw = writer(ROOT / '03_ton_kho_gia_lap.csv',
                    ['ScenarioID', 'AsOfDate', 'Warehouse_ID', 'StockCode', 'InitialStock',
                     'OnOrder', 'LeadTimeDays', 'MOQ', 'EstimatedUnitCostGBP', 'IsSimulated'])
    initial_total = 0
    with sf:
        for sku in sorted(historical_skus):
            initial = math.ceil(recent_demand[sku] / 2)
            initial_total += initial
            sw.writerow(dict(ScenarioID='BASE', AsOfDate=CUTOFF.date().isoformat(),
                             Warehouse_ID='Warehouse_01', StockCode=sku, InitialStock=initial,
                             OnOrder=0, LeadTimeDays=7, MOQ=1,
                             EstimatedUnitCostGBP=f'{0.6 * hist_value[sku] / hist_units[sku]:.4f}',
                             IsSimulated=1))
    scenario = {'ScenarioID': 'BASE', 'AsOfDate': CUTOFF.date().isoformat(),
                'Warehouse_ID': 'Warehouse_01', 'BudgetGBPPerReview': 50000,
                'CapacityUnits': max(1000, math.ceil(initial_total * 1.5)),
                'LeadTimeDays': 7, 'MOQ': 1, 'PurchaseCostRatioToHistoricalSellingPrice': .6,
                'InitialStockRule': 'ceil(total clean sales in previous 14 days / 2)',
                'CapacityRule': 'max(1000, ceil(sum InitialStock * 1.5))',
                'IsSimulated': True,
                'Note': 'Editable scenario assumptions. Capacity measured in units, not physical volume. Country is customer country, not warehouse.'}
    (ROOT / '04_cau_hinh_mo_phong.json').write_text(json.dumps(scenario, indent=2, ensure_ascii=False), encoding='utf-8')
    assert counts['raw_rows'] == counts['clean_rows'] + counts['rejected_rows']
    summary = {**dict(counts), 'sheets': sheets, 'source_sha256': source_hash,
               'distinct_clean_skus': len(skus), 'countries': len(countries),
               'simulated_stock_rows': len(historical_skus), 'simulated_initial_units': initial_total,
               'p99_fit_before': CUTOFF.date().isoformat(), 'rule_hits_overlapping': dict(rule_hits),
               'blacklist': sorted(BLACKLIST)}
    (ROOT / 'ket_qua_xu_ly.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
    (ROOT / 'HUONG_DAN.md').write_text(f'''# Dữ liệu đề tài 6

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
| Gốc | {counts['raw_rows']:,} |
| Sạch | {counts['clean_rows']:,} |
| Bị loại | {counts['rejected_rows']:,} |
| Chặn Quantity | {counts['winsorized_rows']:,} |
| SKU sạch | {len(skus):,} |
| SKU khởi tạo kho giả lập | {len(historical_skus):,} |

Các tệp dùng UTF-8 BOM. Cần nhập StockCode/InvoiceNo/CustomerID dưới dạng Text khi mở bằng Excel để giữ mã. Mở tệp CSV có hơn 1 triệu dòng bằng Spark/Python để đọc đủ dữ liệu.

Chạy lại: python prepare_dataset.py (cần openpyxl). Mọi đầu ra trong thư mục này được ghi lại khi chạy. Tệp Excel gốc dùng chỉ để đọc. Nếu thay mốc chia train/test, cần tính lại P99 từ giai đoạn huấn luyện mới. Bước này chưa tổng hợp tuần, huấn luyện mô hình hoặc mô phỏng hiệu quả đặt hàng.
''', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    main()
