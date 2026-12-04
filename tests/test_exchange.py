import json
import numpy as np
import pytest
from aethercontrol import simulate
from aethercontrol.experiments import example
from aethercontrol.exchange import export_timeseries,export_model,import_exchange
from aethercontrol.errors import ControlError

def test_time_series(tmp_path):
    r=simulate(example("unicycle_path"));out=tmp_path/"exchange"
    export_timeseries(r,out,"right-handed planar x-y, angle CCW from +x")
    q=import_exchange(out)
    np.testing.assert_array_equal(q["time_s"],r.time_s)
    for k in r.arrays: np.testing.assert_array_equal(q["arrays"][k],r.arrays[k])
    assert q["metadata"]["signals"][0]["sample_axis"]==0
    p=out/"exchange.json";m=json.loads(p.read_text());m["members"][0]["path"]="../signals.npz";p.write_text(json.dumps(m))
    with pytest.raises(ControlError): import_exchange(out)

def test_model(tmp_path):
    model=example("first_order_loop").as_dict()["models"][0];out=tmp_path/"model"
    export_model(model,out)
    assert import_exchange(out)["model"]==model
    p=out/"model.json";p.write_text("{}")
    with pytest.raises(ControlError): import_exchange(out)
