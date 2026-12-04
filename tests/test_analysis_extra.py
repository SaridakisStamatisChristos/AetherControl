import numpy as np
import pytest
from aethercontrol.models import StateSpace,TransferFunction
from aethercontrol.analysis import feedback,stability,root_locus,margins,equilibrium,observer_gain
from aethercontrol.metrics import response_metrics,sweep
from aethercontrol.experiments import example

def test_b5_feedback_margins():
    p=TransferFunction([1],[1,1])
    c=TransferFunction([2],[1])
    assert stability(feedback(p,c))["poles"][0]==pytest.approx(-3)
    assert stability(feedback(p,c,1))["poles"][0]==pytest.approx(1)
    g=margins(TransferFunction([2],[1,1]),np.geomspace(.01,100,100))
    assert g["gain_crossings"][0]["omega"]==pytest.approx(np.sqrt(3))
    assert g["gain_crossings"][0]["phase_margin_deg"]==pytest.approx(120,abs=.1)
    np.testing.assert_allclose(np.asarray(root_locus(p,[0,1,2])).ravel(),[-1,-2,-3])

def test_equilibrium_and_observer():
    p=StateSpace([[-1]],[[1]],[[1]],[[0]])
    assert equilibrium(p,[2])["input"][0]==pytest.approx(2)
    assert observer_gain(p,[-3]).gain[0,0]==pytest.approx(2)

def test_sweep_numeric_index():
    rows=sweep(example("first_order_loop"),"c","gain[0][0]",[1,2,3])
    assert len(rows)==3
    assert rows[0][1].arrays["p.out"][-1,0]<rows[2][1].arrays["p.out"][-1,0]

def test_zero_step_metrics():
    m=response_metrics([0,1,2],[0,0,0],[1,1,1],[0,0,0])
    assert m["rise_s"] is None and m["IAE"]==2
