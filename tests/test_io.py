import numpy as np
from aethercontrol import simulate,load_project,save_project
from aethercontrol.experiments import example
from aethercontrol.export import export_run,load_run
from aethercontrol.errors import ControlError
import pytest

def test_roundtrip(tmp_path):
    p=example("first_order_loop");q=tmp_path/"project.json";save_project(p,q)
    assert load_project(q).digest==p.digest
    r=simulate(p);out=tmp_path/"run";export_run(r,out)
    t,a,m=load_run(out)
    np.testing.assert_array_equal(t,r.time_s)
    for k in a: np.testing.assert_array_equal(a[k],r.arrays[k])
    assert m["project_digest"]==p.digest and (out/"signals.png").stat().st_size>1000
    with pytest.raises(ControlError): export_run(r,out)

def test_malformed(tmp_path):
    p=tmp_path/"bad.json";p.write_text('{"schema":NaN}')
    with pytest.raises(ControlError): load_project(p)
    p.write_text('{"a":1,"a":2}')
    with pytest.raises(ControlError): load_project(p)
