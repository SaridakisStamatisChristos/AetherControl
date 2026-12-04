"""Explicit sampled PID and linear estimation recurrences."""
from dataclasses import dataclass
import numpy as np
from .models import array,positive
from .analysis import covariance
from .errors import ControlError

@dataclass(frozen=True)
class PID:
    kp: float
    ki: float
    kd: float=0.
    tau_f: float=.05
    beta: float=1.
    umin: float=-1e9
    umax: float=1e9
    kaw: float=0.
    antiwindup: str="off"

    def __post_init__(self):
        array([self.kp,self.ki,self.kd,self.beta,self.umin,self.umax,self.kaw])
        positive(self.tau_f,"tau_f");positive(self.kaw,"kaw",True)
        if self.umin>=self.umax or self.antiwindup not in ("off","clamping","back-calculation"): raise ControlError("invalid PID options")

    def tick(self,r,y,h,state,advance=True):
        h=positive(h,"sample_s");r,y=array([r,y])
        I,d,prev=state
        if prev is None: prev=y
        a=np.exp(-h/self.tau_f)
        d=a*d+(1-a)*(y-prev)/h if self.kd!=0 else 0.
        raw=self.kp*(self.beta*r-y)+I-self.kd*d
        u=np.clip(raw,self.umin,self.umax)
        delta=self.ki*(r-y)
        if self.antiwindup=="back-calculation": delta+=self.kaw*(u-raw)
        if self.antiwindup=="clamping" and ((raw>=self.umax and delta>0) or (raw<=self.umin and delta<0)): delta=0.
        new=(I+h*delta,d,y) if advance else state
        array([u,raw,I,d])
        if advance: array(new)
        return float(u),new,{"raw":float(raw),"I":float(I),"d":float(d),"saturation":float(u!=raw)}

def observer_step(model,xhat,u,y,L):
    if model.domain!="discrete": raise ControlError("discrete observer required")
    x=array(xhat,(model.n,));u=array(u,(model.m,));y=array(y,(model.p,));L=array(L,(model.n,model.p))
    return array(model.A@x+model.B@u+L@(y-model.C@x-model.D@u))

def kalman_predict(model,x,P,u,Q):
    if model.domain!="discrete": raise ControlError("discrete estimator required")
    x=array(x,(model.n,));P=covariance(P,model.n);Q=covariance(Q,model.n);u=array(u,(model.m,))
    return array(model.A@x+model.B@u),covariance(model.A@P@model.A.T+Q,model.n)

def kalman_correct(model,x,P,z,u,R):
    if model.domain!="discrete": raise ControlError("discrete estimator required")
    x=array(x,(model.n,));P=covariance(P,model.n);R=covariance(R,model.p,True);u=array(u,(model.m,))
    if z is None: return x,P,None,None
    z=array(z,(model.p,));C=model.C
    v=z-C@x-model.D@u;S=C@P@C.T+R
    try: K=np.linalg.solve(S,C@P).T
    except np.linalg.LinAlgError as e: raise ControlError("singular innovation",code="NUMERICAL_FAILURE") from e
    M=np.eye(model.n)-K@C
    return array(x+K@v),covariance(M@P@M.T+K@R@K.T,model.n),v,float(v@np.linalg.solve(S,v))
