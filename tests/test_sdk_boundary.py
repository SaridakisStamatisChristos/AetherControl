import json
import subprocess
import sys
import numpy as np
import pytest
from aethercontrol import Project,StateSpace,analyze,simulate
from aethercontrol.experiments import example,names
from aethercontrol.export import load_run
from aethercontrol.errors import ControlError

def test_public_analysis():
    s=StateSpace([[-1]],[[1]],[[1]],[[0]])
    t=np.arange(11)*.1
    r=analyze(s,{"kind":"step","time_s":t})
    np.testing.assert_allclose(r.data["output"][:,0],1-np.exp(-t),rtol=1e-9,atol=1e-11)
    assert not r.data["output"].flags.writeable
    assert analyze(s,{"kind":"poles"}).data["classification"]=="stable"

@pytest.mark.parametrize("name",names())
def test_gallery_parameter_edit(name):
    p=example(name);d=p.as_dict()
    block=next((b for b in d["graph"]["blocks"] if b["kind"] in ("step","constant")),None)
    if block is None:
        block=next(b for b in d["graph"]["blocks"] if "x0" in b["params"])
        block["params"]["x0"][0]+=0.2
    elif block["kind"]=="step": block["params"]["after"]+=0.2
    elif isinstance(block["params"]["value"],list): block["params"]["value"][0]+=0.2
    else: block["params"]["value"]+=0.2
    a,b=simulate(p),simulate(Project.from_dict(d))
    assert a.complete and b.complete
    assert any(not np.array_equal(a.arrays[k],b.arrays[k]) for k in a.arrays)

def test_seed_and_partial_prefix():
    p=example("noisy_kalman");a=simulate(p);b=simulate(p)
    for k in a.arrays: np.testing.assert_array_equal(a.arrays[k],b.arrays[k])
    calls=iter([False]*17+[True])
    c=simulate(p,cancel=lambda:next(calls))
    assert not c.complete and len(c.time_s)==17
    for k in c.arrays: np.testing.assert_array_equal(c.arrays[k],a.arrays[k][:17])

def test_cli_installed_equivalence(tmp_path):
    p=tmp_path/"project é.json";out=tmp_path/"run output"
    def cli(*args):
        return subprocess.run([sys.executable,"-m","aethercontrol",*map(str,args)],cwd=tmp_path,capture_output=True,text=True,check=True)
    cli("--help")
    assert json.loads(cli("doctor","--json").stdout)["numpy"]
    cli("examples","copy","first_order_loop","--out",p)
    assert json.loads(cli("validate",p,"--json").stdout)["valid"]
    cli("simulate",p,"--out",out)
    t,a,_=load_run(out);r=simulate(example("first_order_loop"))
    np.testing.assert_array_equal(t,r.time_s)
    for k in a: np.testing.assert_array_equal(a[k],r.arrays[k])
    cli("analyze",p,"--model","plant","--kind","bode","--out",tmp_path/"bode.json")
    config=tmp_path/"design.json";config.write_text('{"Q":[[1]],"R":[[1]]}')
    cli("design",p,"--model","plant","--method","lqr","--config",config,"--out",tmp_path/"gain.json")
    cli("sweep",p,"--parameter","graph.blocks.c.params.gain[0][0]","--values","1,2","--out",tmp_path/"sweep")
    (out/"metrics.json").write_text("{}\n")
    with pytest.raises(ControlError,match="integrity"): load_run(out)
