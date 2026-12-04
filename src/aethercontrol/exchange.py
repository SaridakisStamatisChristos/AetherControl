"""Standalone Aether exchange/1 envelope; no sibling import or execution."""
import os
import shutil
import tempfile
from pathlib import Path
from importlib.metadata import version
import numpy as np
from .errors import ControlError
from .schema import canonical,parse_model,identifier
from .export import digest,checked_json,checked_npz,_key
from .units import channel_units

def _publish(out,kind,metadata,writer):
    p=Path(out)
    if p.exists(): raise ControlError("exchange output exists")
    p.parent.mkdir(parents=True,exist_ok=True)
    temp=Path(tempfile.mkdtemp(prefix=".exchange-",dir=p.parent))
    try:
        writer(temp)
        members=[{"path":x.name,"sha256":digest(x),"bytes":x.stat().st_size} for x in sorted(temp.iterdir())]
        envelope={"schema":"aether.exchange/1","kind":kind,"producer":{"name":"AetherControl","version":version("aethercontrol")},"members":members,"limitations":["Standalone protocol only; peer runtime interoperability not certified"],**metadata}
        (temp/"exchange.json").write_bytes(canonical(envelope))
        if p.exists(): raise ControlError("exchange output exists")
        os.rename(temp,p)
        return envelope
    finally:
        if temp.exists(): shutil.rmtree(temp)

def export_timeseries(result,out,frame="declared project coordinates"):
    if not result.complete or not isinstance(frame,str) or not frame.strip(): raise ControlError("complete run and explicit coordinate frame required")
    arrays=result.arrays;t=result.time_s
    signals=[{"name":k,"key":_key(k),"shape":list(v.shape),"dtype":"float64","unit":result.units[k],"sample_axis":0,"interpolation":"linear display only; no resampling"} for k,v in arrays.items()]
    metadata={"project_id":result.project_snapshot.as_dict()["id"],"project_digest":result.project_digest,"source_file_digest":result.source_file_digest,"timebase":{"sample_s":result.config.sample_s,"samples":len(t),"unit":"s","coordinate":"t[k]=k*Ts"},"coordinate_frame":frame,"signals":signals,"provenance":{"config":vars(result.config)}}
    def writer(temp): np.savez_compressed(temp/"signals.npz",time_s=t,**{_key(k):v for k,v in arrays.items()})
    return _publish(out,"time_series",metadata,writer)

def export_model(model_spec,out,frame="declared model state coordinates"):
    s=parse_model(model_spec)
    if not isinstance(frame,str) or not frame.strip(): raise ControlError("explicit coordinate frame required")
    meta={"coordinate_frame":frame,"timebase":{"domain":s.domain,"sample_s":s.sample_s},"signals":[],"provenance":{"model_id":model_spec["id"]}}
    return _publish(out,"lti_model",meta,lambda temp:(temp/"model.json").write_bytes(canonical(model_spec)))

def _verify(path):
    p=Path(path);meta=checked_json(p/"exchange.json")
    if meta.get("schema")!="aether.exchange/1": raise ControlError("unknown exchange schema",code="UNSUPPORTED_MODEL")
    if meta.get("kind") not in ("time_series","lti_model","table","figure_manifest"): raise ControlError("unsupported exchange kind",code="UNSUPPORTED_MODEL")
    if not isinstance(meta.get("coordinate_frame"),str) or not meta["coordinate_frame"].strip(): raise ControlError("coordinate frame missing")
    members=meta.get("members")
    if not isinstance(members,list) or len(members)!=1: raise ControlError("invalid member list")
    member=members[0];name=member.get("path")
    expected={"time_series":"signals.npz","lti_model":"model.json","table":"table.json","figure_manifest":"figure.json"}[meta["kind"]]
    if name!=expected: raise ControlError("unsafe or unexpected member path")
    q=p/name
    if q.is_symlink() or q.resolve().parent!=p.resolve() or q.stat().st_size>180_000_000 or q.stat().st_size!=member.get("bytes") or digest(q)!=member.get("sha256"):
        raise ControlError("exchange member integrity or size failure")
    return q,meta

def import_exchange(path):
    q,meta=_verify(path)
    if meta["kind"]=="lti_model":
        m=checked_json(q);s=parse_model(m)
        if meta["timebase"]!={"domain":s.domain,"sample_s":s.sample_s}: raise ControlError("exchange clock mismatch")
        return {"metadata":meta,"model":m}
    if meta["kind"]=="table":
        payload=checked_json(q);_validate_table(payload)
        return {"metadata":meta,"table":payload}
    if meta["kind"]=="figure_manifest":
        payload=checked_json(q);_validate_figure(payload)
        return {"metadata":meta,"figure":payload}
    tb=meta.get("timebase",{});h=tb.get("sample_s");n=tb.get("samples")
    if type(n) is not int or not 1<=n<=1_000_000 or not isinstance(h,(float,int)) or not np.isfinite(h) or h<=0 or tb.get("unit")!="s": raise ControlError("invalid exchange clock")
    signals=meta.get("signals")
    if not isinstance(signals,list) or len(signals)>999: raise ControlError("signal list limit")
    keys={}
    for s in signals:
        name=s["name"]
        if not isinstance(name,str) or name.count(".")!=1: raise ControlError("invalid signal name")
        for part in name.split("."): identifier(part)
        if name in keys or s["key"]!=_key(name) or s["dtype"]!="float64" or s["sample_axis"]!=0: raise ControlError("invalid signal descriptor")
        shape=s["shape"]
        if not isinstance(shape,list) or len(shape)!=2 or shape[0]!=n or type(shape[1]) is not int or not 1<=shape[1]<=128: raise ControlError("invalid exchange shape")
        channel_units(s["unit"],shape[1]);keys[name]=s["key"]
    if len(set(keys.values()))!=len(keys): raise ControlError("duplicate array key")
    data=checked_npz(q,["time_s",*keys.values()]);t=data.pop("time_s")
    if t.shape!=(n,) or not np.array_equal(t,np.arange(n,dtype=float)*h): raise ControlError("time grid mismatch")
    arrays={}
    for s in signals:
        a=data[s["key"]]
        if list(a.shape)!=s["shape"] or not np.isfinite(a).all(): raise ControlError("invalid signal array")
        a.setflags(write=False);arrays[s["name"]]=a
    t.setflags(write=False)
    return {"metadata":meta,"time_s":t,"arrays":arrays}

def _validate_table(payload):
    if not isinstance(payload,dict) or set(payload)!={"columns","rows"}: raise ControlError("invalid table structure")
    columns=payload["columns"];rows=payload["rows"]
    if not isinstance(columns,list) or not 1<=len(columns)<=128 or not isinstance(rows,list) or len(rows)>100_000: raise ControlError("table bounds")
    names=[]
    for c in columns:
        if not isinstance(c,dict) or set(c)!={"name","unit"}: raise ControlError("invalid table column")
        identifier(c["name"]);channel_units(c["unit"],1);names.append(c["name"])
    if len(set(names))!=len(names): raise ControlError("duplicate table column")
    from .models import array
    if rows: array(rows,(len(rows),len(columns)),"table.rows")

def export_table(columns,rows,out,provenance,frame="declared table coordinates"):
    payload={"columns":columns,"rows":rows};_validate_table(payload)
    if not isinstance(frame,str) or not frame.strip() or not isinstance(provenance,dict): raise ControlError("table provenance/frame required")
    return _publish(out,"table",{"coordinate_frame":frame,"timebase":None,"signals":[],"provenance":provenance},lambda temp:(temp/"table.json").write_bytes(canonical(payload)))

def _validate_figure(payload):
    import re
    if not isinstance(payload,dict) or set(payload)!={"project_digest","run_id","members"}: raise ControlError("invalid figure manifest")
    if not isinstance(payload["project_digest"],str) or not re.fullmatch("[0-9a-f]{64}",payload["project_digest"]) or not isinstance(payload["run_id"],str) or not payload["run_id"]: raise ControlError("invalid figure identity")
    members=payload["members"]
    if not isinstance(members,dict) or not members or not members.keys()<={"signals.svg","signals.png","signals.mp4","signals.csv","arrays.npz","metrics.json"} or any(not isinstance(v,str) or not re.fullmatch("[0-9a-f]{64}",v) for v in members.values()): raise ControlError("invalid figure members")

def export_figure_manifest(run_directory,out):
    """Export inert references and hashes, not a claim that peer figures are present."""
    from .export import load_run
    _,_,m=load_run(run_directory)
    payload={"project_digest":m["project_digest"],"run_id":m["run_id"],"members":{k:v for k,v in m["members"].items() if k in {"signals.svg","signals.png","signals.mp4","signals.csv","arrays.npz","metrics.json"}}}
    _validate_figure(payload)
    return _publish(out,"figure_manifest",{"coordinate_frame":"declared source-run coordinates","timebase":m["config"],"signals":[],"provenance":{"source_run":m["run_id"]}},lambda temp:(temp/"figure.json").write_bytes(canonical(payload)))
