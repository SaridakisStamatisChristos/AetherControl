"""Additional independent closure oracles, not production-output snapshots."""
import numpy as np
import pytest
from aethercontrol import Project,StateSpace,TransferFunction,simulate
from aethercontrol.analysis import margins,stability,tick_count
from aethercontrol.errors import ControlError
from aethercontrol.experiments import example
from aethercontrol.inspection import derived_signals
from aethercontrol.visual import scene_data,interpolate

def test_a4_resource_preflight(monkeypatch):
    with pytest.raises(ControlError,match="RESOURCE_LIMIT"): tick_count(1e-300,1.)
    with pytest.raises(ControlError,match="RESOURCE_LIMIT"): tick_count(.001,1000.)
    d=example("first_order_loop").as_dict()
    d["run"].update(sample_s=.01,duration_s=9999.99)
    d["models"]=[]
    d["graph"]={"blocks":[{"id":"s","kind":"constant","params":{"value":[0]*128,"unit":"1"}}],"edges":[],"probes":["s.out"]}
    import aethercontrol.graph as graph
    def forbidden(*args): raise AssertionError("allocated grid before resource rejection")
    monkeypatch.setattr(graph,"time_grid",forbidden)
    with pytest.raises(ControlError,match="RESOURCE_LIMIT"): simulate(Project.from_dict(d))

def test_a5_clock_mutant_detected():
    h=.01;a=np.exp(-h);b=1-a;k=np.arange(501)
    expected=2/3*(1-(a-2*b)**k)
    mutant=2/3*(1-(a-2*b)**(k+1))
    with pytest.raises(AssertionError): np.testing.assert_allclose(mutant,expected,rtol=1e-9,atol=1e-11)

def test_b4_defective_stable_poles_not_certified():
    s=StateSpace([[-1,1e6],[0,-1]],[[0],[1]],[[1,0]],[[0]])
    assert stability(s)["classification"]=="boundary_or_uncertain"

def test_b5_multiple_crossings():
    s=TransferFunction([.5],[1,.2,1])
    roots=np.sqrt(np.sort(np.roots([1,-1.96,.75])))
    result=margins(s,np.geomspace(.01,10,501))
    np.testing.assert_allclose([r["omega"] for r in result["gain_crossings"]],roots,rtol=1e-9)
    assert not result["global_complete"]

def test_estimator_residual_has_measurement_coordinates():
    d=example("observer_estimate").as_dict()
    d["models"][0]["C"]=[[2.]]
    r=simulate(Project.from_dict(d))
    rows={name:a for name,a,_ in derived_signals(r)}
    np.testing.assert_allclose(rows["e measurement residual"],r.arrays["p.out"]-2*r.arrays["e.out"])
    np.testing.assert_allclose(rows["e simulated state error"],r.arrays["p.x"]-r.arrays["e.out"])

def test_missing_residual_and_visual_interpolation():
    r=simulate(example("noisy_kalman"))
    rows={name:a for name,a,_ in derived_signals(r)}
    assert np.isnan(rows["e measurement residual"][40:43]).all()
    t=np.array([0.,1.]);a=np.array([[0,0,np.pi-.1],[2,4,np.pi+.1]])
    np.testing.assert_allclose(interpolate(t,a,.5),[1,2,np.pi])
    d=scene_data(t,{"p.out":a},{"kind":"unicycle","signal":"p.out"},.5)
    np.testing.assert_allclose(d["state"],[1,2,np.pi])
    np.testing.assert_array_equal(d["bounds"],a[:,:2])
    motor=scene_data(t,{"p.x":np.array([[0.,2.],[0.,4.]])},{"kind":"motor","signal":"p.x"},1.)
    assert motor["angle"]==pytest.approx(3.)
