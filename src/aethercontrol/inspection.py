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
    from .schema import parse_model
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
            model=next(m for m in d["models"] if m["id"]==block["params"]["model_id"])
            s=parse_model(model)
            u=next((e["from"] for e in d["graph"]["edges"] if e["to"]==bid+".u"),None)
            if source in a and a[source].shape[1]==s.p and (not np.any(s.D) or u in a):
                predicted=a[est]@s.C.T
                if np.any(s.D): predicted=predicted+a[u]@s.D.T
                residual=a[source]-predicted
                valid=bid+".measurement_valid"
                if valid in a: residual=np.where(a[valid]>0,residual,np.nan)
                rows.append((bid+" measurement residual",residual,result.units[source]))
            # Truth is available only in the simulated experiment with an explicit
            # mapping; never infer state equality from matching vector width.
            truth=block["params"].get("model_id")
            plant=next((v for v in d["graph"]["blocks"] if v["kind"]=="plant" and v["params"]["model_id"]==truth and v["id"]+".out"==source),None)
            if plant and plant["id"]+".x" in a:
                key=plant["id"]+".x"
                if a[key].shape==a[est].shape and result.units[key]==result.units[est]:
                    rows.append((bid+" simulated state error",a[key]-a[est],result.units[est]))
        if block["kind"]=="kalman" and est in a and var in a:
            low,high=uncertainty(a[est],a[var])
            for i in range(low.shape[1]):
                rows.append((f"{bid} state {i} ±1σ",np.column_stack([low[:,i],high[:,i]]),channel_label(result.units,est,i)))
    return rows
