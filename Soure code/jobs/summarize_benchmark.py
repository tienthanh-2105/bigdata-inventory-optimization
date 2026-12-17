import csv,json,statistics
from pathlib import Path
p=Path('/app/output');u=p/'upgrade'
results=[json.loads((u/f'benchmark_{n}workers.json').read_text()) for n in (1,2,3)]
reference=results[0]['checksums'][0]
assert all(len(r['timed_seconds'])==3 for r in results)
assert all(check==reference for r in results for check in r['checksums'])
assert len({r['logical_rows'] for r in results})==1
one=statistics.median(results[0]['timed_seconds'])
table=[{'Workers':r['workers'],'LogicalRows':r['logical_rows'],
        'MedianSeconds':statistics.median(r['timed_seconds']),
        'Speedup':one/statistics.median(r['timed_seconds']),
        'MinSeconds':min(r['timed_seconds']),'MaxSeconds':max(r['timed_seconds'])} for r in results]
with (u/'benchmark_summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(table[0]));w.writeheader();w.writerows(table)
summary={'status':'passed','table':table,'same_checksums':True,'repeats_per_setting':3,
         'limitations':['Same physical machine, shared CPU/RAM/disk.','Warm aggregation execution only, Spark startup excluded.',
                       'One experiment ordered 2,1,3 workers; not randomized across independent repetitions.',
                       '10x is synthetic warehouse expansion in memory/query only, not independently observed records or a materialized 10x HDFS dataset.',
                       'No RF training/feature-building benchmark has been run.']}
(u/'benchmark_summary.json').write_text(json.dumps(summary,indent=2))
lines=['# Benchmark tổng hợp Spark','',f"Tổng hợp {table[0]['LogicalRows']:,} dòng logic (giao dịch Clean × 10 mã kho giả). Mỗi cấu hình ba lần, lấy trung vị sau một lần làm nóng 1×.",
       '', '| Worker | Trung vị (giây) | Speedup so với 1 worker |','|---:|---:|---:|',
       *[f"| {r['Workers']} | {r['MedianSeconds']:.3f} | {r['Speedup']:.3f}× |" for r in table],
       '', 'Tất cả lần chạy có cùng số nhóm và tổng số lượng/doanh số. Speedup = thời gian 1 worker chia thời gian cấu hình đang xét.',
       '', '## Giới hạn','',
       '- Cùng một máy vật lý, chia sẻ CPU/RAM/đĩa. Đo tác vụ tổng hợp ETL, không đo huấn luyện RF hoặc tạo đặc trưng.',
       '- Thời gian không bao gồm khởi động Spark. Dữ liệu được nhân bản logic trong query, không ghi một bản 10× ra HDFS.',
       '- Thứ tự cấu hình 2,1,3; chưa lặp hoán đổi thứ tự độc lập. Cache hệ điều hành và tác vụ nền vẫn có thể ảnh hưởng.',
       '- Đây là bằng chứng thực nghiệm cục bộ, không bảo đảm thêm worker luôn nhanh hơn hoặc đạt cùng speedup trên cụm nhiều máy.',
       '- Worker thứ ba được dừng sau đo, cụm được khôi phục hai worker mặc định.']
(p/'KET_QUA_BENCHMARK.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(json.dumps(summary,indent=2))
