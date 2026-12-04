import numpy as np
from scipy.integrate import trapezoid
from .models import array
from .errors import ControlError

def response_metrics(t,y,r,u):
    t=array(t);y=array(y,t.shape);r=array(r,t.shape);u=array(u,t.shape)
    if t.ndim!=1 or len(t)<2 or np.any(np.diff(t)<=0): raise ControlError("invalid metric clock")
    error=r-y;delta=r[-1]-r[0]
    # A constant reference is treated as an already-commanded step from y[0].
    base=r[0] if delta else y[0];delta=r[-1]-base
    rise=overshoot=settling=None
    if delta:
        a=(y-base)/delta
        def crossing(level):
            indices=np.flatnonzero(a>=level)
            if not len(indices): return None
            i=indices[0]
            return float(t[0] if i==0 else t[i-1]+(t[i]-t[i-1])*(level-a[i-1])/(a[i]-a[i-1]))
        low,high=crossing(.1),crossing(.9)
        if low is not None and high is not None: rise=high-low
        overshoot=float(max(0.,max(a)-1)*100)
        bad=np.flatnonzero(abs(y-r[-1])>.02*abs(delta))
        i=int(bad[-1])+1 if len(bad) else 0
        if i<len(t): settling=float(t[i])
    return {"rise_s":rise,"overshoot_pct":overshoot,"settling_s":settling,"observed_window_only":True,"IAE":float(trapezoid(abs(error),t)),"ISE":float(trapezoid(error**2,t)),"effort":float(trapezoid(u**2,t))}

def sweep(project,block,parameter,values):
    from .schema import Project
    from .graph import simulate
    values=list(values)
    if not 1<=len(values)<=100: raise ControlError("sweep limit")
    results=[]
    for value in values:
        value=array(value,()).item();d=project.as_dict()
        matches=[b for b in d["graph"]["blocks"] if b["id"]==block]
        if len(matches)!=1 or parameter not in matches[0]["params"]: raise ControlError("unknown sweep parameter")
        p=matches[0]["params"]
        if type(p[parameter]) not in (int,float): raise ControlError("only scalar parameters supported")
        p[parameter]=value
        results.append((value,simulate(Project.from_dict(d))))
    return results
