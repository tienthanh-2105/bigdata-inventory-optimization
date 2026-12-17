import hashlib,json,time,urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

target=Path('/app/output/wheels');target.mkdir(exist_ok=True)
for name,version in [('numpy','1.26.4'),('scipy','1.13.1')]:
    info=json.load(urllib.request.urlopen(f'https://pypi.org/pypi/{name}/{version}/json',timeout=20))
    wheel=next(x for x in info['urls'] if 'cp310-cp310-manylinux_2_17_x86_64.manylinux2014_x86_64' in x['filename'])
    size=wheel['size'];chunk=1024*1024
    def fetch(start):
        end=min(size-1,start+chunk-1)
        for attempt in range(4):
            try:
                req=urllib.request.Request(wheel['url'],headers={'Range':f'bytes={start}-{end}'})
                with urllib.request.urlopen(req,timeout=30) as r:
                    assert r.status==206
                    data=r.read()
                assert len(data)==end-start+1
                return data
            except Exception:
                if attempt==3:raise
    with ThreadPoolExecutor(max_workers=8) as pool:
        data=b''.join(pool.map(fetch,range(0,size,chunk)))
    assert hashlib.sha256(data).hexdigest()==wheel['digests']['sha256']
    (target/wheel['filename']).write_bytes(data)
    print(name,len(data),'SHA256 verified',flush=True)
