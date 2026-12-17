import json,sys,time,urllib.request
desired=int(sys.argv[1])
for _ in range(30):
    status=json.load(urllib.request.urlopen('http://spark-master:8080/json/',timeout=10))
    if status['aliveworkers']==desired:
        print('WORKERS_READY',desired);break
    time.sleep(1)
else:raise RuntimeError('Spark workers did not reach expected count')
