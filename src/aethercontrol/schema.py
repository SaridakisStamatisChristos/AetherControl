"""Strict JSON boundary, semantic hashing and atomic storage."""
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from dataclasses import dataclass
from .errors import ControlError
from .models import StateSpace,TransferFunction,array
from .analysis import tick_count
from .units import validate_unit

def canonical(x):
    try: return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False,ensure_ascii=False).encode("utf-8")
    except (TypeError,ValueError) as e: raise ControlError(str(e)) from e

def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise ControlError("duplicate key",k)
        result[k]=v
    return result

def reject_constant(s): raise ControlError("nonfinite JSON",s)

def fields(x,required,optional=(),path=""):
    if not isinstance(x,dict) or not set(required)<=x.keys() or x.keys()-set(required)-set(optional):
        raise ControlError("missing or unknown fields",path)

def identifier(x):
    if not isinstance(x,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}",x): raise ControlError("invalid identifier")
    return x

@dataclass(frozen=True)
class RunConfig:
    sample_s: float
    duration_s: float
    seed: int=42
    solver: str="zoh"
    rtol: float=1e-8
    atol_scale: float=1e-10
    def __post_init__(self):
        tick_count(self.sample_s,self.duration_s)
        if type(self.seed) is not int or not 0<=self.seed<2**64: raise ControlError("invalid seed")
        if self.solver not in ("zoh","RK45","DOP853","Radau","BDF"): raise ControlError("invalid solver")
        t=array([self.rtol,self.atol_scale])
        if min(t)<=0: raise ControlError("positive tolerances required")

def parse_model(m):
    fields(m,("id","kind","domain"),("sample_s","A","B","C","D","states","inputs","outputs","numerator","denominator"),"models")
    identifier(m["id"])
    if m["kind"]=="state_space":
        if set(m)&{"numerator","denominator"}: raise ControlError("transfer fields on state-space model")
        try:
            import numpy as np
            if m["A"]==[] and m["B"]==[]:
                D=array(m["D"])
                if D.ndim!=2: raise ControlError("static gain D must be matrix")
                return StateSpace(np.empty((0,0)),np.empty((0,D.shape[1])),m["C"],D,m["domain"],m.get("sample_s"))
            return StateSpace(*(m[k] for k in "ABCD"),m["domain"],m.get("sample_s"))
        except KeyError as e: raise ControlError("missing matrix",str(e)) from e
    if m["kind"]=="transfer_function":
        if set(m)&{"A","B","C","D"}: raise ControlError("matrix fields on transfer model")
        try: return TransferFunction(m["numerator"],m["denominator"],m["domain"],m.get("sample_s")).to_ss()
        except KeyError as e: raise ControlError("missing polynomial",str(e)) from e
    raise ControlError("unknown model",code="UNSUPPORTED_MODEL")

@dataclass(frozen=True)
class Project:
    _bytes: bytes
    _source_digest: str | None=None
    @classmethod
    def from_dict(cls,d):
        fields(d,("schema","id","title","models","graph","run"),("layout","extensions"))
        if d["schema"]!="aether.control.project/1": raise ControlError("unsupported schema",code="UNSUPPORTED_MODEL")
        identifier(d["id"])
        if not isinstance(d["title"],str): raise ControlError("title must be text")
        if not isinstance(d["models"],list) or len(d["models"])>500: raise ControlError("model list limit")
        ids=[]
        for m in d["models"]:
            s=parse_model(m);ids.append(m["id"])
            for name,n in (("states",s.n),("inputs",s.m),("outputs",s.p)):
                if name in m:
                    if not isinstance(m[name],list) or len(m[name])!=n: raise ControlError("metadata dimensions",name)
                    for meta in m[name]:
                        fields(meta,("name","unit"),("scale",),name)
                        if not all(isinstance(meta[k],str) and meta[k] for k in ("name","unit")): raise ControlError("invalid metadata",name)
                        validate_unit(meta["unit"])
                        if "scale" in meta and array(meta["scale"],()).item()<=0: raise ControlError("invalid scale",name)
        if len(set(ids))!=len(ids): raise ControlError("duplicate model ID")
        try: RunConfig(**d["run"])
        except TypeError as e: raise ControlError(str(e),"run") from e
        fields(d["graph"],("blocks","edges","probes"))
        if any(not isinstance(d["graph"][k],list) for k in ("blocks","edges","probes")): raise ControlError("graph arrays required","graph")
        for i,node in enumerate(d["graph"]["blocks"]): fields(node,("id","kind","params"),path=f"graph.blocks[{i}]")
        for i,edge in enumerate(d["graph"]["edges"]): fields(edge,("from","to"),path=f"graph.edges[{i}]")
        if any(not isinstance(x,str) for x in d["graph"]["probes"]): raise ControlError("probe names must be strings","graph.probes")
        if "extensions" in d and (not isinstance(d["extensions"],dict) or any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*(?:\\.[A-Za-z][A-Za-z0-9_-]*)+",k) for k in d["extensions"])): raise ControlError("extensions must be namespaced object","extensions")
        if "layout" in d:
            fields(d["layout"],(),("positions","theme","display_units"),"layout")
            positions=d["layout"].get("positions",{})
            if not isinstance(positions,dict): raise ControlError("layout positions must be object")
            for k,v in positions.items():
                identifier(k);array(v,(2,),"layout.positions."+k)
        b=canonical(d)
        if len(b)>8*1024*1024: raise ControlError("project too large",code="RESOURCE_LIMIT")
        return cls(b)
    def as_dict(self): return json.loads(self._bytes)
    @property
    def digest(self):
        d=self.as_dict()
        for k in ("title","layout"): d.pop(k,None)
        d["models"]=sorted(d["models"],key=lambda m:m["id"])
        g=d["graph"]
        g["blocks"]=sorted(g["blocks"],key=lambda b:b["id"])
        g["edges"]=sorted(g["edges"],key=lambda e:(e["to"],e["from"]))
        g["probes"]=sorted(g["probes"])
        d["run"]=vars(RunConfig(**d["run"]))
        return hashlib.sha256(canonical(d)).hexdigest()
    @property
    def file_digest(self): return hashlib.sha256(self._bytes).hexdigest()
    @property
    def source_file_digest(self): return self._source_digest or self.file_digest

def load_project(path):
    p=Path(path)
    with p.open("rb") as f: b=f.read(8*1024*1024+1)
    if len(b)>8*1024*1024: raise ControlError("project too large",code="RESOURCE_LIMIT")
    try:
        project=Project.from_dict(json.loads(b.decode("utf-8"),object_pairs_hook=unique,parse_constant=reject_constant))
        return Project(project._bytes,hashlib.sha256(b).hexdigest())
    except (UnicodeError,json.JSONDecodeError,RecursionError) as e: raise ControlError(str(e),"project") from e

def save_project(project,path):
    from .graph import compile_graph
    compile_graph(project)
    p=Path(path);fd,tmp=tempfile.mkstemp(dir=p.parent,prefix=".aether-")
    try:
        with os.fdopen(fd,"wb") as f: f.write(project._bytes);f.flush();os.fsync(f.fileno())
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
