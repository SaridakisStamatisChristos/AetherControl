import numpy as np
from scipy.integrate import trapezoid
from .models import array
from .errors import ControlError

def response_metrics(t,y,r,u,reference_before=None):
    t=array(t);y=array(y,t.shape);r=array(r,t.shape);u=array(u,t.shape)
    if t.ndim!=1 or len(t)<2 or np.any(np.diff(t)<=0): raise ControlError("invalid metric clock")
    error=r-y
    base=r[0] if reference_before is None else array(reference_before,()).item()
    delta=r[-1]-base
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
    window=max(2,int(np.ceil(len(t)*.1)))
    return {"steady_error":float(np.mean(error[-window:])),"steady_window_s":float(t[-1]-t[-window]),"rise_s":rise,"overshoot_pct":overshoot,"settling_s":settling,"observed_window_only":True,"IAE":float(trapezoid(abs(error),t)),"ISE":float(trapezoid(error**2,t)),"effort":float(trapezoid(u**2,t))}

def sweep(project,block,parameter,values):
    from .schema import Project
    from .graph import simulate
    values=list(values)
    if not 1<=len(values)<=100: raise ControlError("sweep limit")
    results=[]
    import re
    match=re.fullmatch(r"([A-Za-z_]+)((?:\[\d+\])*)",parameter)
    if not match: raise ControlError("invalid parameter path")
    name=match.group(1);indices=[int(i) for i in re.findall(r"\[(\d+)\]",match.group(2))]
    for value in values:
        value=array(value,()).item();d=project.as_dict()
        matches=[b for b in d["graph"]["blocks"] if b["id"]==block]
        if len(matches)!=1 or name not in matches[0]["params"]: raise ControlError("unknown sweep parameter")
        p=matches[0]["params"]
        container=p;key=name
        for i in indices:
            if not isinstance(container[key],list) or i>=len(container[key]): raise ControlError("invalid numeric index")
            container,key=container[key],i
        if type(container[key]) not in (int,float): raise ControlError("only numeric leaf parameters supported")
        container[key]=value
        results.append((value,simulate(Project.from_dict(d))))
    return results
