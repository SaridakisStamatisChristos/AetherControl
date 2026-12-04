import math
import numpy as np
import pytest
from aethercontrol.controllers import PID

def test_pid_independent_recurrence():
    # Fixed 10-sample experiment; compare every state, not just output.
    references=[0,3,3,3,2,-1,-1,0,1,1]
    measurements=[0,.1,.2,.3,.5,.5,.2,0,-.1,.1]
    p=PID(1.7,.8,.25,.12,.9,-.6,.6,1.3,"back-calculation")
    state=(.2,0,None)
    I,d,last=.2,0,measurements[0]
    a=math.exp(-.05/.12)
    for r,y in zip(references,measurements):
        d=a*d+(1-a)*(y-last)/.05
        raw=1.7*(.9*r-y)+I-.25*d
        clipped=max(-.6,min(.6,raw))
        expected_I=I+.05*(.8*(r-y)+1.3*(clipped-raw))
        u,state,debug=p.tick(r,y,.05,state)
        np.testing.assert_allclose([u,*state,debug["raw"],debug["I"],debug["d"]],[clipped,expected_I,d,y,raw,I,d],rtol=0,atol=1e-11)
        I,last=expected_I,y

def test_antiwindup():
    a=PID(2,2,umin=-1,umax=1)
    b=PID(2,2,umin=-1,umax=1,kaw=1,antiwindup="back-calculation")
    sa=sb=(0,0,None)
    for _ in range(100):
        _,sa,_=a.tick(4,0,.1,sa);_,sb,_=b.tick(4,0,.1,sb)
    assert abs(sb[0])<abs(sa[0])
    assert PID(1,0,1).tick(3,0,.1,(0,0,None))[2]["d"]==pytest.approx(0)
