import json
from pathlib import Path
from streamlit.testing.v1 import AppTest
from inventory_engine import allocation
import duckdb

p=Path('/app/output');r=json.loads((p/'steps5_6_result.json').read_text(encoding='utf-8'))
assert r['version']=='upgrade_v2'
with duckdb.connect(str(p/'warehouse.duckdb'),read_only=True) as db:
    rows=db.execute('select * from plan_candidates').fetchdf().to_dict('records')
    assert len(rows)==300
    assert db.execute('select count(*) from forecast_upgrade where Horizon=1').fetchone()[0]>7800
assert sum(x['AllocatedQty'] for x in allocation(rows,0,r['capacity_units'],r['occupied_including_inbound']))==0
at=AppTest.from_file('/app/dashboard/app.py',default_timeout=60).run()
assert not at.exception,at.exception
assert len(at.tabs)==4
assert any('v2' in x.value for x in at.caption)
at.number_input[0].set_value(0.).run();assert not at.exception,at.exception
at.number_input[0].set_value(50000.).run();assert not at.exception,at.exception
at.text_input[0].set_value('NO_SUCH_SKU').run();assert not at.exception,at.exception
at.text_input[0].set_value('').run();assert not at.exception,at.exception
at.multiselect[0].set_value([]).run();assert not at.exception,at.exception
(p/'upgrade/dashboard_verification.json').write_text(json.dumps({'status':'passed','checks':['v2 dataset and forecast table','four tabs render','v2 forecast labels','zero budget clears orders','restore budget','unmatched SKU','empty groups']},indent=2))
print('UPGRADED_DASHBOARD_VERIFIED')
