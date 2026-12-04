import numpy as np
import pytest
from aethercontrol.models import TransferFunction, StateSpace
from aethercontrol.controllers import kalman_correct
from aethercontrol.errors import ControlError

def test_tiny_nonzero_direct_feedthrough_is_retained():
    m=TransferFunction([1e-16, 1.], [1., 2.]).to_ss()
    assert m.D[0,0] == 1e-16
    for s in (1j, 2j, 100j):
        expected=(1e-16*s+1)/(s+2)
        actual=(m.C@np.linalg.solve(s*np.eye(m.n)-m.A,m.B)+m.D)[0,0]
        np.testing.assert_allclose(actual,expected,rtol=1e-13,atol=1e-15)

def test_kalman_correct_requires_discrete_clock():
    m=StateSpace([[-1]],[[1]],[[1]],[[0]])
    with pytest.raises(ControlError): kalman_correct(m,[0],[[1]],[1],[0],[[1]])

def test_independent_oracle_rejects_wrong_feedback_sign():
    h=.01
    t=np.arange(501)*h
    a=np.exp(-h); b=1-a
    expected=(2/3)*(1-(a-2*b)**np.arange(len(t)))
    mutant=np.zeros_like(t)
    for k in range(len(t)-1): mutant[k+1]=(a+2*b)*mutant[k]+2*b
    with pytest.raises(AssertionError):
        np.testing.assert_allclose(mutant,expected,rtol=1e-9,atol=1e-11)
