import numpy as np
import pytest
from importlib.resources import files
from aethercontrol import StateSpace, Project, load_project, simulate, compile_graph, frequency_response, lqr
from aethercontrol.analysis import time_grid,forced_response,step_response,impulse_response,stability,ranks
from aethercontrol.controllers import PID,kalman_correct,observer_step
from aethercontrol.errors import ControlError

def test_b1_exact():
    t=time_grid(.01,2)
    s=StateSpace([[-2]],[[3]],[[1]],[[0]])
    np.testing.assert_allclose(step_response(s,t)[:,0],1.5*(1-np.exp(-2*t)),rtol=1e-9,atol=1e-11)
    s=StateSpace([[0,1],[0,0]],[[0],[1]],[[1,0]],[[0]])
    x,_=forced_response(s,t,np.ones((len(t),1)))
    np.testing.assert_allclose(x[:,0],t*t/2,rtol=1e-9,atol=1e-11)
    np.testing.assert_allclose(x[:,1],t,rtol=1e-9,atol=1e-11)

def test_b2_impulse():
    s=StateSpace([[-1]],[[1]],[[1]],[[2]])
    t=time_grid(.01,1)
    y,d=impulse_response(s,t)
    np.testing.assert_allclose(y[:,0],np.exp(-t),rtol=1e-9,atol=1e-11)
    np.testing.assert_equal(d,[2])
    s=StateSpace([[.5]],[[1]],[[1]],[[0]],"discrete",.01)
    y,d=impulse_response(s,t)
    assert d is None and y[0,0]==0 and y[1,0]==1

def test_b3_b4():
    s=StateSpace([[-1]],[[1]],[[1]],[[0]])
    f=frequency_response(s,[1])
    assert f["db"][0,0,0]==pytest.approx(-3.0102999566)
    assert f["phase_deg"][0,0,0]==pytest.approx(-45)
    s=StateSpace([[0,1],[0,0]],[[0],[1]],[[1,0]],[[0]])
    assert stability(s)["classification"]=="boundary_or_uncertain"
    assert ranks(s)["controllability"]==ranks(s)["observability"]==2
    assert not frequency_response(s,[0])["valid"][0]

def test_a4_clock():
    assert len(time_grid(.1,.3))==4
    for h,t in [(0,1),(.03,1),(1e-20,1)]:
        with pytest.raises(ControlError): time_grid(h,t)

def fixture():
    return load_project(files("aethercontrol").joinpath("data/first_order_loop.json"))

def test_c3_closed_loop():
    p=fixture();r=simulate(p);a=np.exp(-.01);x=0.;expected=[]
    for k in range(501):
        expected.append(x);x=(3*a-2)*x+2*(1-a)
    assert r.complete and len(r.time_s)==501
    np.testing.assert_allclose(r.arrays["p.out"][:,0],expected,rtol=1e-9,atol=1e-11)

def test_c2_feedthrough_and_permutation():
    p=fixture();d=p.as_dict();d["models"][0]["D"]=[[1]]
    with pytest.raises(ControlError,match="ALGEBRAIC_LOOP"): compile_graph(Project.from_dict(d))
    d=p.as_dict();d["graph"]["blocks"].reverse()
    np.testing.assert_array_equal(simulate(p).arrays["p.out"],simulate(Project.from_dict(d)).arrays["p.out"])

def test_a2_hash():
    p=fixture();d=p.as_dict();d["layout"]={}
    assert Project.from_dict(d).digest==p.digest
    d["graph"]["blocks"][2]["params"]["gain"]=[[3]]
    assert Project.from_dict(d).digest!=p.digest

def test_c4_pid():
    c=PID(2,1,1,umin=-1,umax=1,kaw=2,antiwindup="back-calculation")
    u,s,debug=c.tick(3,0,.1,(0.,0.,None))
    assert u==1 and debug["d"]==0 and s[0]==pytest.approx(-.7)
    c=PID(0,-1,umin=-1,umax=1,antiwindup="clamping")
    _,s,_=c.tick(2,0,.1,(-2,0,None))
    assert s[0]==-2

def test_d1_lqr():
    s=StateSpace([[0]],[[1]],[[1]],[[0]])
    assert lqr(s,[[1]],[[1]]).gain[0,0]==pytest.approx(1)
    s=StateSpace([[1]],[[1]],[[1]],[[0]],"discrete",.1)
    p=(1+np.sqrt(5))/2
    assert lqr(s,[[1]],[[1]]).gain[0,0]==pytest.approx(p/(1+p))

def test_d2_d3():
    s=StateSpace([[.8]],[[1]],[[1]],[[0]],"discrete",.1)
    x,p,_,_=kalman_correct(s,[0],[[1]],[2],[0],[[1]])
    np.testing.assert_allclose(x,[1]);np.testing.assert_allclose(p,[[.5]])
    x=np.array([1.])
    for k in range(8):
        x=observer_step(s,x,[0],[0],[[.3]])
        np.testing.assert_allclose(x,[.5**(k+1)])

def test_cancel():
    r=simulate(fixture(),cancel=lambda:True)
    assert not r.complete and len(r.time_s)==0
