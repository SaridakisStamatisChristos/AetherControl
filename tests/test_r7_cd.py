"""C/D gates with explicit independent recurrences."""
import numpy as np
import pytest
from aethercontrol import Project,simulate,StateSpace,compile_graph
from aethercontrol.errors import ControlError
from aethercontrol.analysis import lqr,place_poles,equilibrium,observer_gain
from aethercontrol.controllers import PID,kalman_correct,kalman_predict
from aethercontrol.experiments import example
from aethercontrol.metrics import response_metrics,sweep
from aethercontrol.tuning import tune_pid

def project(blocks,edges,probes,duration=.3):
    return Project.from_dict({"schema":"aether.control.project/1","id":"oracle","title":"oracle","models":[],"graph":{"blocks":[{"id":i,"kind":k,"params":p} for i,k,p in blocks],"edges":[{"from":a,"to":b} for a,b in edges],"probes":probes},"run":{"sample_s":.1,"duration_s":duration}})

def test_c1_vector_fanout():
    r=simulate(project([("a","constant",{"value":[1,2],"unit":"1"}),("b","sum",{"signs":[1,-1],"width":2,"unit":"1"}),("c","gain",{"gain":[[1,2],[0,1],[-1,0]],"input_unit":"1","output_unit":"1"})],[("a.out","b.in0"),("a.out","b.in1"),("a.out","c.in")],["b.out","c.out"]))
    np.testing.assert_equal(r.arrays["b.out"],np.zeros((4,2)))
    np.testing.assert_equal(r.arrays["c.out"],np.tile([5,2,-1],(4,1)))

def test_c2_delay_loop():
    r=simulate(project([("d","unit_delay",{"initial":[1],"unit":"1"}),("g","gain",{"gain":[[2]],"input_unit":"1","output_unit":"1"})],[("d.out","g.in"),("g.out","d.in")],["d.out"]))
    np.testing.assert_equal(r.arrays["d.out"][:,0],[1,2,4,8])

def test_c2_integrators_old_states():
    r=simulate(project([("a","constant",{"value":1,"unit":"m/s^2"}),("v","integrator",{"initial":[0],"unit":"m/s"}),("x","integrator",{"initial":[0],"unit":"m"})],[("a.out","v.in"),("v.out","x.in")],["v.out","x.out"]))
    np.testing.assert_allclose(r.arrays["v.out"][:,0],[0,.1,.2,.3],atol=1e-14)
    np.testing.assert_allclose(r.arrays["x.out"][:,0],[0,0,.01,.03],atol=1e-14)

def test_c3_tick_and_mutation():
    p=project([("s","step",{"before":0,"after":2,"time_s":.3,"unit":"1"})],[],["s.out"])
    r=simulate(p);np.testing.assert_equal(r.arrays["s.out"][:,0],[0,0,0,2])
    d=p.as_dict();d["graph"]["blocks"][0]["params"]["time_s"]=.15
    with pytest.raises(ControlError): compile_graph(Project.from_dict(d))
    d=p.as_dict()
    def change(): d["graph"]["blocks"][0]["params"]["after"]=999;return False
    np.testing.assert_equal(simulate(p,cancel=change).arrays["s.out"],r.arrays["s.out"])

def test_c4_last_tick():
    pid=PID(1,1,1);state=(.2,.3,0.)
    u,new,debug=pid.tick(1,.5,.1,state,advance=False)
    assert new==state and debug["I"]==.2 and np.isfinite(u)
    for kwargs in ({"tau_f":0},{"umin":1,"umax":0}):
        with pytest.raises(ControlError): PID(1,1,**kwargs)

def test_c5_metrics_and_sweep():
    m=response_metrics([0,1,2],[0,.5,1],[1,1,1],[2,2,2],0)
    assert m["IAE"]==1 and m["ISE"]==.75 and m["effort"]==8 and m["rise_s"]==pytest.approx(1.6)
    assert response_metrics([0,1],[0,0],[1,1],[0,0],0)["settling_s"] is None
    p=example("first_order_loop")
    for value,result in sweep(p,"c","gain[0][0]",[.5,1,2]):
        d=p.as_dict();d["graph"]["blocks"][2]["params"]["gain"]=[[value]]
        np.testing.assert_array_equal(result.arrays["p.out"],simulate(Project.from_dict(d)).arrays["p.out"])
    with pytest.raises(ControlError): sweep(p,"c","gain[9][0]",[1])
    q=tune_pid(example("pid_saturation"),"c","p",[1],[-1,1])
    assert q["trials"][0]["status"]=="invalid_trial" and q["winner"]["ki"]==1

def test_d1_infeasible():
    s=StateSpace([[1]],[[0]],[[1]],[[0]])
    with pytest.raises(ControlError): lqr(s,[[1]],[[1]])
    with pytest.raises(ControlError): lqr(s,[[1]],[[0]])
    with pytest.raises(ControlError): equilibrium(StateSpace([[-1]],[[0]],[[1]],[[0]]),[1])
    with pytest.raises(ControlError): place_poles(StateSpace([[0,1],[0,0]],[[0],[1]],[[1,0]],[[0]]),[-2,-2])

def test_d2_estimated_feedback():
    d=example("observer_estimate").as_dict();g=d["graph"]
    g["blocks"][0]={"id":"u","kind":"state_feedback","params":{"gain":[[.4]],"input_unit":"1","output_unit":"1"}}
    g["edges"].append({"from":"e.out","to":"u.in"})
    r=simulate(Project.from_dict(d));assert r.complete
    x=np.array([1.,0.]);expected=[]
    for _ in r.time_s:
        expected.append(x.copy());x=np.array([[.98,-.008],[.3,.672]])@x
    np.testing.assert_allclose(np.column_stack([r.arrays["p.out"][:,0],r.arrays["e.out"][:,0]]),expected,rtol=1e-9,atol=1e-11)
    s=StateSpace([[0,1],[0,0]],[[0],[1]],[[1,0]],[[0]])
    np.testing.assert_allclose(np.sort(observer_gain(s,[-3,-4]).poles),[-4,-3],atol=1e-8)

def test_d3_missing_and_noise():
    r=simulate(example("noisy_kalman"));assert r.complete
    np.testing.assert_equal(r.arrays["e.measurement_valid"][40:43,0],[0,0,0])
    assert np.all(np.diff(r.arrays["e.variance"][39:43,0])>0)
    s=StateSpace([[1]],[[0]],[[1]],[[0]],"discrete",1)
    with pytest.raises(ControlError): kalman_correct(s,[0],[[1]],[1],[0],[[0]])
    with pytest.raises(ControlError): kalman_predict(s,[0],[[1]],[0],[[-1]])

def test_d4_straight_unicycle():
    d=example("unicycle_path").as_dict();d["graph"]["blocks"][0]["params"]["value"]=[2,0]
    r=simulate(Project.from_dict(d));np.testing.assert_allclose(r.arrays["p.out"][:,0],2*r.time_s,atol=1e-10)
    np.testing.assert_equal(r.arrays["p.out"][:,1:],0)
