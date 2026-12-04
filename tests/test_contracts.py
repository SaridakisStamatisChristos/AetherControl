import copy
import math
import numpy as np
import pytest
from aethercontrol import Project,StateSpace,TransferFunction,compile_graph,simulate,save_project
from aethercontrol.errors import ControlError
from aethercontrol.experiments import example
from aethercontrol.analysis import frequency_response,forced_response,time_grid
from aethercontrol.units import convert

def mutate(d,case):
    if case=="future": d["schema"]="aether.control.project/2"
    elif case=="unknown": d["surprise"]=1
    elif case=="id": d["id"]="../bad"
    elif case=="model_duplicate": d["models"].append(copy.deepcopy(d["models"][0]))
    elif case=="A": d["models"][0]["A"]=[[1,2]]
    elif case=="B": d["models"][0]["B"]=[[1],[2]]
    elif case=="D": d["models"][0]["D"]=[[float("nan")]]
    elif case=="domain": d["models"][0]["domain"]="discrete"
    elif case=="unit": d["models"][0]["inputs"][0]["unit"]="unknown"
    elif case=="clock": d["run"]["sample_s"]=0
    elif case=="duration": d["run"]["duration_s"]=.003
    elif case=="seed": d["run"]["seed"]=-1
    elif case=="solver": d["run"]["solver"]="arbitrary"
    elif case=="duplicate_block": d["graph"]["blocks"].append(copy.deepcopy(d["graph"]["blocks"][0]))
    elif case=="callback": d["graph"]["blocks"][0]["params"]["callback"]="exec"
    elif case=="duplicate_edge": d["graph"]["edges"].append(copy.deepcopy(d["graph"]["edges"][0]))
    elif case=="missing_edge": d["graph"]["edges"].pop()
    elif case=="unknown_source": d["graph"]["edges"][0]["from"]="missing.out"
    elif case=="mismatch": d["graph"]["blocks"][2]["params"]["input_unit"]="m"
    elif case=="probe": d["graph"]["probes"].append("none.out")
    elif case=="bounds": d["layout"]["positions"]["r"]=[float("inf"),1]
    elif case=="extensions": d["extensions"]=[]
    return d

@pytest.mark.parametrize("case",["future","unknown","id","model_duplicate","A","B","D","domain","unit","clock","duration","seed","solver","duplicate_block","callback","duplicate_edge","missing_edge","unknown_source","mismatch","probe","bounds","extensions"])
def test_invalid(case):
    with pytest.raises(ControlError): compile_graph(Project.from_dict(mutate(example("first_order_loop").as_dict(),case)))

def test_atomic_replace_failure(tmp_path,monkeypatch):
    p=example("first_order_loop");path=tmp_path/"project.json";path.write_bytes(b"old")
    import os
    def fail(*args): raise OSError("injected replace failure")
    monkeypatch.setattr(os,"replace",fail)
    with pytest.raises(OSError): save_project(p,path)
    assert path.read_bytes()==b"old"

def test_static_and_transfer():
    s=StateSpace(np.empty((0,0)),np.empty((0,3)),np.empty((2,0)),[[1,2,3],[4,5,6]])
    _,y=forced_response(s,[0,.1],[[1,1,1],[1,2,3]])
    np.testing.assert_equal(y,[[6,15],[14,32]])
    p=TransferFunction([1],[1,1]).to_ss()
    g=frequency_response(p,[0,1,2])["complex"][:,0,0]
    np.testing.assert_allclose(g,1/(1+1j*np.array([0,1,2])),atol=1e-10)
    with pytest.raises(ControlError): TransferFunction([1,1],[1])
    with pytest.raises(ControlError): TransferFunction([1],[0])

def test_permutations_and_units():
    p=example("first_order_loop");target=simulate(p).arrays["p.out"]
    rng=np.random.default_rng(42)
    for _ in range(30):
        d=p.as_dict();rng.shuffle(d["graph"]["blocks"]);rng.shuffle(d["graph"]["edges"])
        q=Project.from_dict(d)
        assert q.digest==p.digest
        np.testing.assert_array_equal(simulate(q).arrays["p.out"],target)
    assert convert(60,"rpm","rad/s")==pytest.approx(2*math.pi)

def test_discrete_geometric_and_singular_integrator():
    t=time_grid(.1,2)
    s=StateSpace([[.8]],[[1]],[[1]],[[0]],"discrete",.1)
    _,y=forced_response(s,t,np.ones((len(t),1)))
    np.testing.assert_allclose(y[:,0],(1-.8**np.arange(len(t)))/.2,rtol=1e-9,atol=1e-11)
    s=StateSpace([[0]],[[1]],[[1]],[[0]])
    _,y=forced_response(s,t,np.ones((len(t),1)),[3])
    np.testing.assert_allclose(y[:,0],3+t,rtol=1e-9,atol=1e-11)
