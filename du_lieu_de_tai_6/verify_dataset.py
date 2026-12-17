"""Re-read delivered files and reconcile their values, IDs and counts."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
summary = json.loads((ROOT / 'ket_qua_xu_ly.json').read_text(encoding='utf-8'))
cutoff = datetime(2011, 6, 1)


def rows(name):
    with (ROOT / name).open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


caps = {r['StockCode']: int(r['QuantityP99']) for r in rows('nguong_P99_theo_SKU.csv')}
rejected = {(r['SourceSheet'], r['SourceRow']) for r in rows('giao_dich_bi_loai.csv') if r['RejectReasons']}
assert len(rejected) == summary['rejected_rows']
n = capped = 0
clean_keys = set()
recent = Counter()
prior_skus = set()
prior_quantities = defaultdict(list)
bad = set(summary['blacklist'])
for r in rows('02_giao_dich_sach.csv'):
    q, original, price = int(r['Quantity']), int(r['QuantityOriginal']), float(r['UnitPrice'])
    dt = datetime.fromisoformat(r['InvoiceDate'])
    key = (r['SourceSheet'], r['SourceRow'])
    assert key not in rejected and key not in clean_keys
    clean_keys.add(key)
    assert 0 < q <= original and price > 0
    assert not r['InvoiceNo'].upper().startswith('C') and r['StockCode'].upper() not in bad
    assert q == min(original, caps.get(r['StockCode'], original))
    assert int(r['WasWinsorized']) == int(q < original)
    assert abs(float(r['Revenue']) - q * price) < .001
    assert abs(float(r['RevenueOriginal']) - original * price) < .001
    if dt < cutoff:
        prior_skus.add(r['StockCode'])
        prior_quantities[r['StockCode']].append(original)
        if dt >= cutoff - timedelta(days=14):
            recent[r['StockCode']] += q
    n += 1
    capped += int(q < original)
assert n == summary['clean_rows'] and capped == summary['winsorized_rows']
import math
for sku, values in prior_quantities.items():
    assert caps[sku] == sorted(values)[math.ceil(.99 * len(values)) - 1]
raw_n = 0
for r in rows('01_giao_dich_chuan_hoa.csv'):
    key = (r['SourceSheet'], r['SourceRow'])
    assert (key in clean_keys) != (key in rejected)
    raw_n += 1
assert raw_n == n + len(rejected) == summary['raw_rows']
stocks = list(rows('03_ton_kho_gia_lap.csv'))
assert {r['StockCode'] for r in stocks} == prior_skus
for r in stocks:
    assert int(r['InitialStock']) == math.ceil(recent[r['StockCode']] / 2)
    assert r['IsSimulated'] == '1' and r['AsOfDate'] == '2011-06-01'
    assert int(r['LeadTimeDays']) == 7 and int(r['MOQ']) == 1
    assert r['Warehouse_ID'] == 'Warehouse_01'
config = json.loads((ROOT / '04_cau_hinh_mo_phong.json').read_text(encoding='utf-8'))
assert sum(int(r['InitialStock']) for r in stocks) <= config['CapacityUnits']
assert hashlib.sha256((ROOT.parent / 'online_retail_II.xlsx').read_bytes()).hexdigest() == summary['source_sha256']
result = {'status': 'passed', 'raw_rows': raw_n, 'clean_rows': n,
          'rejected_rows': len(rejected), 'winsorized_rows': capped,
          'simulated_skus': len(stocks), 'original_excel_unchanged': True}
(ROOT / 'kiem_tra_du_lieu.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps(result, indent=2))
