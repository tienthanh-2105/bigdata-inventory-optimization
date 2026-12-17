"""Execute actual Streamlit app and test input-driven plan behavior."""
import json,time
from pathlib import Path
from streamlit.testing.v1 import AppTest

t=time.perf_counter()
at=AppTest.from_file('/app/dashboard/app.py',default_timeout=60).run()
assert not at.exception,at.exception
assert len(at.tabs)==4
assert int(at.metric[0].value)>0
at.number_input[0].set_value(0.).run()
assert not at.exception,at.exception
assert at.metric[0].value=='0'
assert at.metric[1].value=='0'
at.number_input[0].set_value(50000.).run()
assert not at.exception,at.exception
assert int(at.metric[0].value)>0
at.text_input[0].set_value('NO_SUCH_SKU').run()
assert not at.exception,at.exception
assert at.metric[0].value=='0'
at.text_input[0].set_value('').run()
at.multiselect[0].set_value([]).run()
assert not at.exception,at.exception
assert at.metric[0].value=='0'
result={'status':'passed','checks':['four tabs render','budget zero clears allocations','restore budget restores orders','unmatched SKU','empty groups'],
        'test_elapsed_seconds':round(time.perf_counter()-t,2)}
Path('/app/output/dashboard_test.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result))
