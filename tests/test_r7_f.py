import csv
import json
import subprocess
import sys
import numpy as np
import pytest
from aethercontrol import Project,simulate
from aethercontrol.experiments import example
from aethercontrol.export import export_run,load_run
from aethercontrol.exchange import export_timeseries,export_model,export_table,export_figure_manifest,import_exchange
from aethercontrol.errors import ControlError

def test_f1_exit_codes(tmp_path):
    def cli(*args):
        return subprocess.run([sys.executable,"-m","aethercontrol",*map(str,args)],cwd=tmp_path,capture_output=True,text=True)
    p=tmp_path/"invalid.json";p.write_text('{"schema":"bad"}')
    a=cli("validate",p,"--json");assert a.returncode==2 and not json.loads(a.stdout)["valid"]
    d=example("first_order_loop").as_dict();d["schema"]="aether.control.project/99";p.write_text(json.dumps(d))
    a=cli("validate",p,"--json");assert a.returncode==3 and json.loads(a.stdout)["diagnostics"][0]["code"]=="UNSUPPORTED_MODEL"
    d=example("sampled_delay").as_dict();d["graph"]={"blocks":[{"id":"d","kind":"unit_delay","params":{"initial":[1e100],"unit":"1"}},{"id":"g","kind":"gain","params":{"gain":[[1e100]],"input_unit":"1","output_unit":"1"}}],"edges":[{"from":"d.out","to":"g.in"},{"from":"g.out","to":"d.in"}],"probes":["d.out"]}
    p.write_text(json.dumps(d));out=tmp_path/"partial";a=cli("simulate",p,"--out",out)
    assert a.returncode==4 and not load_run(out)[2]["complete"]
    q=subprocess.check_output([sys.executable,"-c","import sys,aethercontrol; assert not any(k.startswith('PySide6') for k in sys.modules); print('headless')"],cwd=tmp_path,text=True)
    assert q.strip()=="headless"

def test_f2_csv_cancel_and_absent_encoder(tmp_path,monkeypatch):
    r=simulate(example("first_order_loop"));out=tmp_path/"export"
    export_run(r,out)
    with (out/"signals.csv").open(newline="",encoding="utf-8") as f:
        rows=list(csv.reader(f))
    assert rows[0][0]=="time_s" and all(" (1)" in k for k in rows[0][1:])
    a=np.asarray(rows[1:],dtype=float)
    np.testing.assert_equal(a[:,0],r.time_s)
    np.testing.assert_equal(a[:,1:],np.column_stack(list(r.arrays.values())))
    target=tmp_path/"cancel"
    with pytest.raises(ControlError,match="CANCELLED"): export_run(r,target,cancel=lambda:True)
    assert not target.exists() and not list(tmp_path.glob(".aether-*"))
    import aethercontrol.export as ex
    monkeypatch.setattr(ex.shutil,"which",lambda _:None)
    with pytest.raises(ControlError,match="DEPENDENCY_UNAVAILABLE"): export_run(r,tmp_path/"no_encoder",("mp4",))
    assert not (tmp_path/"no_encoder").exists()
    with pytest.raises(ControlError): export_run(r,out)

def test_f3_peer_fixtures(tmp_path):
    # These are standalone envelopes, not tests of sibling executables.
    p=example("first_order_loop");r=simulate(p)
    grid=tmp_path/"grid";export_timeseries(r,grid,"Grid edge scalar samples")
    signal=tmp_path/"signal";export_timeseries(r,signal,"AetherSignal scalar sampled time series")
    physics=tmp_path/"physics";u=simulate(example("unicycle_path"));export_timeseries(u,physics,"right-handed planar metres; angle CCW from +x")
    math=tmp_path/"math";export_model(p.as_dict()["models"][0],math,"state coordinates")
    table=tmp_path/"table";export_table([{"name":"gain","unit":"1"},{"name":"IAE","unit":"s"}],[[1.,2.],[2.,1.]],table,{"experiment":"standalone fixture"})
    run=tmp_path/"run";export_run(r,run);scholar=tmp_path/"scholar";export_figure_manifest(run,scholar)
    for folder in (grid,signal,physics):
        result=import_exchange(folder);assert result["metadata"]["coordinate_frame"]
        assert result["arrays"] and result["time_s"].dtype==np.float64
    assert import_exchange(math)["model"]==p.as_dict()["models"][0]
    assert import_exchange(table)["table"]["rows"]==[[1,2],[2,1]]
    assert import_exchange(scholar)["figure"]["project_digest"]==r.project_digest
    m=signal/"exchange.json";q=json.loads(m.read_text());q["timebase"]["sample_s"]*=2;m.write_text(json.dumps(q))
    with pytest.raises(ControlError): import_exchange(signal)
    q["schema"]="aether.exchange/99";m.write_text(json.dumps(q))
    with pytest.raises(ControlError): import_exchange(signal)

def test_f4_output_failure(tmp_path):
    r=simulate(example("first_order_loop"))
    f=tmp_path/"file";f.write_text("unchanged")
    with pytest.raises(ControlError): export_run(r,f)
    assert f.read_text()=="unchanged"
