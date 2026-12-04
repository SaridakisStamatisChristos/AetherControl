"""Independent A/B acceptance oracles; all frequencies rad/s, clocks seconds."""
import io
import zipfile
import numpy as np
import pytest
from aethercontrol import Project,StateSpace,TransferFunction,simulate
from aethercontrol.analysis import (discretize,forced_response,step_response,frequency_response,stability,pbh,series,parallel,feedback,margins,sampled_closed_loop,place_poles)
from aethercontrol.models import motor,pendulum
from aethercontrol.errors import ControlError
from aethercontrol.experiments import example
from aethercontrol.export import checked_npz

def test_a2_finite_roundtrips():
    rng=np.random.default_rng(550)
    for value in rng.uniform(-100,100,100):
        p=example("first_order_loop").as_dict();p["graph"]["blocks"][2]["params"]["gain"]=[[float(value)]]
        a=Project.from_dict(p);b=Project.from_dict(a.as_dict())
        assert a.digest==b.digest and a._bytes==b._bytes

def test_a2_malicious_array(tmp_path):
    p=tmp_path/"bomb.npz";header=io.BytesIO()
    np.lib.format.write_array_header_1_0(header,{"descr":"<f8","fortran_order":False,"shape":(10**12,)})
    with zipfile.ZipFile(p,"w",compression=zipfile.ZIP_DEFLATED) as z: z.writestr("time_s.npy",header.getvalue())
    with pytest.raises(ControlError): checked_npz(p,["time_s"])

def test_a3_physical_derivatives():
    np.testing.assert_equal(pendulum([0,0],[0]),[0,0])
    s=motor(L=.5,R=2,J=.25,b=.1,Ke=.2,Kt=.3)
    np.testing.assert_allclose(s.A@[2.,3.]+s.B@[5.,.1],[(5-4-.6)/.5,(.6-.3-.1)/.25],atol=1e-13)
    for kw in ({"L":0},{"J":0},{"R":0}):
        with pytest.raises(ControlError): motor(**kw)
    for kw in ({"m":0},{"l":0}):
        with pytest.raises(ControlError): pendulum([0,0],[0],**kw)
    with pytest.raises(ControlError): TransferFunction([1],[1e-320,1])
    with pytest.raises(ControlError): StateSpace([[True,0],[0,-1]],[[1],[0]],[[1,0]],[[0]])

def test_a4_nonfinite_prefix():
    d=example("sampled_delay").as_dict();d["graph"]={"blocks":[{"id":"d","kind":"unit_delay","params":{"initial":[1e100],"unit":"1"}},{"id":"g","kind":"gain","params":{"gain":[[1e100]],"input_unit":"1","output_unit":"1"}}],"edges":[{"from":"d.out","to":"g.in"},{"from":"g.out","to":"d.in"}],"probes":["d.out"]}
    r=simulate(Project.from_dict(d))
    assert not r.complete and len(r.time_s)==2 and np.isfinite(r.arrays["d.out"]).all()

def test_b1_small_and_overflow():
    s=StateSpace([[0]],[[3]],[[1]],[[0]])
    np.testing.assert_allclose(discretize(s,1e-12).B,[[3e-12]],rtol=1e-12,atol=0)
    with pytest.raises(ControlError,match="NUMERICAL_FAILURE"): discretize(StateSpace([[1000]],[[1]],[[1]],[[0]]),1.)

def test_b2_mimo_held():
    s=StateSpace([[.5]],[[1,2]],[[1],[3]],[[0,0],[1,0]],"discrete",.1)
    t=np.arange(4)*.1;u=np.array([[1,0],[0,2],[-1,1],[0,0.]])
    x,y=forced_response(s,t,u,[2])
    np.testing.assert_allclose(x[:,0],[2,2,5,3.5])
    np.testing.assert_allclose(y,np.column_stack([x[:,0],3*x[:,0]+u[:,0]]))
    np.testing.assert_allclose(step_response(s,t,1)[:,0],[0,2,3,3.5])
    with pytest.raises(ControlError): step_response(s,t,2)
    with pytest.raises(ControlError): forced_response(s,[0,.1,.25],u[:3])

def test_b3_frequency_masks():
    s=TransferFunction([1],[1,-.5],"discrete",.1)
    w=np.array([0,1,10]);np.testing.assert_allclose(frequency_response(s,w)["complex"][:,0,0],1/(np.exp(1j*w*.1)-.5))
    with pytest.raises(ControlError): frequency_response(s,[32])
    g=StateSpace(np.empty((0,0)),np.empty((0,2)),np.empty((2,0)),[[-2,0],[0,3]])
    a=frequency_response(g,[1]);np.testing.assert_allclose(a["singular_values"],[[3,2]],rtol=1e-9,atol=1e-11);assert abs(a["phase_deg"][0,0,0])==180
    q=frequency_response(TransferFunction([0],[1]),[1]);assert np.isneginf(q["db"][0,0,0]) and not q["magnitude_nonzero"][0,0,0]

def test_b4_hidden_modes():
    for poles,domain,expected in [([-1,-2],"continuous","stable"),([1,-2],"continuous","unstable"),([.5,1.1],"discrete","unstable"),([.5,1],"discrete","boundary_or_uncertain")]:
        s=StateSpace(np.diag(poles),[[0],[1]],[[0,1]],[[0]],domain,.1 if domain=="discrete" else None)
        assert stability(s)["classification"]==expected
        assert any(not row["observable"] and not row["controllable"] for row in pbh(s))

def test_b5_algebra():
    p=TransferFunction([1],[1,1]);c=TransferFunction([2],[1])
    for w in [0,.5,2]:
        g=lambda s:frequency_response(s,[w])["complex"][0,0,0]
        np.testing.assert_allclose(g(series(p,c)),2/(1+1j*w))
        np.testing.assert_allclose(g(parallel(p,c)),2+1/(1+1j*w))
    assert frequency_response(feedback(p,c),[0])["complex"][0,0,0]==pytest.approx(2/3)
    assert margins(TransferFunction([.5],[1,1]),np.geomspace(.01,100,50))["gain_crossings"]==[]

def test_d1_sampled_poles():
    s=StateSpace([[0,1],[0,0]],[[0],[1]],[[1,0]],[[0]])
    k=place_poles(s,[-2,-3]);np.testing.assert_allclose(np.sort(k.poles),[-3,-2],atol=1e-8)
    np.testing.assert_allclose(np.sort(sampled_closed_loop(s,k.gain,.1)["poles"]),np.sort(np.linalg.eigvals([[.97,.075],[-.6,.5]])),atol=1e-8)
