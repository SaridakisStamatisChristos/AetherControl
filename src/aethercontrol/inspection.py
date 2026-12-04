"""Plot-only numerical helpers; raw recorded arrays are never modified."""
import numpy as np
from .errors import ControlError

def minmax_indices(y,buckets):
    y=np.asarray(y)
    if y.ndim!=1 or type(buckets) is not int or buckets<1: raise ControlError("invalid decimation request")
    if len(y)<=2*buckets: return np.arange(len(y))
    edges=np.linspace(0,len(y),buckets+1,dtype=int);indices={0,len(y)-1}
    for lo,hi in zip(edges[:-1],edges[1:]):
        if hi>lo:
            segment=y[lo:hi];indices.add(lo+int(np.argmin(segment)));indices.add(lo+int(np.argmax(segment)))
    return np.array(sorted(indices),dtype=int)

def uncertainty(estimate,variance):
    x=np.asarray(estimate);v=np.asarray(variance)
    if x.shape!=v.shape or not np.isfinite(x).all() or not np.isfinite(v).all() or np.any(v<0): raise ControlError("invalid uncertainty arrays")
    sigma=np.sqrt(v)
    return x-sigma,x+sigma

def derived_signals(result):
    from .export import channel_label
    d=result.project_snapshot.as_dict();a=result.arrays;rows=[]
    metric=d.get("extensions",{}).get("aether.control.metrics",{})
    if isinstance(metric,dict) and metric.get("reference") in a and metric.get("response") in a:
        r,y=metric["reference"],metric["response"]
        if a[r].shape==a[y].shape and result.units[r]==result.units[y]:
            rows.append(("tracking error",a[r]-a[y],result.units[y]))
    for block in d["graph"]["blocks"]:
        bid=block["id"];est=bid+".out";var=bid+".variance"
        if block["kind"] in ("observer","kalman") and est in a:
            source=next((e["from"] for e in d["graph"]["edges"] if e["to"]==bid+".y"),None)
            if source in a and a[source].shape==a[est].shape and result.units[source]==result.units[est]:
                rows.append((bid+" measurement minus estimate",a[source]-a[est],result.units[est]))
        if block["kind"]=="kalman" and est in a and var in a:
            low,high=uncertainty(a[est],a[var])
            for i in range(low.shape[1]):
                rows.append((f"{bid} state {i} ±1σ",np.column_stack([low[:,i],high[:,i]]),channel_label(result.units,est,i)))
    return rows
