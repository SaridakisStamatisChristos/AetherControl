"""Single-rate typed graph. Feedthrough dependencies are output-specific."""
from dataclasses import dataclass
from graphlib import TopologicalSorter,CycleError
import hashlib
import numpy as np
from scipy.integrate import solve_ivp
from .errors import ControlError
from .models import array,positive,pendulum,unicycle
from .schema import Project,RunConfig,parse_model,identifier,fields
from .analysis import discretize,time_grid,tick_count
from .units import channel_units,derivative_unit
from .controllers import PID,observer_step,kalman_predict,kalman_correct

@dataclass(frozen=True)
class CompiledPlan:
    project: Project

@dataclass(frozen=True)
class RunResult:
    time_s: object
    arrays: object
    project_digest: str
    complete: bool
    diagnostics: tuple
    config: RunConfig
    units: object
    project_snapshot: Project
    source_file_digest: str

def _compile(project,config,allow_incomplete=False,ports_only=False):
    d=project.as_dict();g=d["graph"]
    if not isinstance(g["blocks"],list) or not 1<=len(g["blocks"])<=500: raise ControlError("block count")
    models={m["id"]:(parse_model(m),m) for m in d["models"]}
    blocks={}; ins={};outs={};deps={};states={};runtime={}
    def port(b,name,width,unit,inputs=False):
        if type(width) is not int or not 1<=width<=128: raise ControlError("invalid port",b)
        (ins if inputs else outs)[b+"."+name]=(width,channel_units(unit,width))
    for node in g["blocks"]:
        fields(node,("id","kind","params"))
        b=identifier(node["id"]);kind=node["kind"];p=node["params"]
        if b in blocks or not isinstance(p,dict): raise ControlError("duplicate block or invalid params",b)
        blocks[b]=(kind,p)
        def i(name,w,u): port(b,name,w,u,True)
        def o(name,w,u,dependency=()):
            port(b,name,w,u);deps[b+"."+name]=[b+"."+v for v in dependency]
        unit=p.get("unit","1")
        if kind in ("constant","step","ramp","sine","seeded_noise"):
            required={"constant":["value"],"step":["before","after","time_s"],"ramp":["slope"],"sine":["amplitude","omega"],"seeded_noise":["std"]}[kind]
            fields(p,required,("unit","offset","phase"),b)
            for k,v in p.items():
                if k!="unit": array(v,None if kind=="constant" and k=="value" else (),b+"."+k)
            if kind=="seeded_noise": positive(p["std"],b,True)
            if kind=="step":
                event=positive(p["time_s"],b,True)/config.sample_s
                if not np.isfinite(event) or abs(event-round(event))>1e-9: raise ControlError("step time must be on the logical clock",b,"DOMAIN_MISMATCH")
            v=array(p["value"]) if kind=="constant" else np.zeros(1)
            if v.ndim>1: raise ControlError("constant vector",b)
            o("out",int(v.size),unit)
        elif kind in ("gain","state_feedback"):
            fields(p,("gain","input_unit","output_unit"),(),b)
            m=array(p["gain"])
            if m.ndim!=2: raise ControlError("gain matrix",b)
            runtime[b]=m if kind=="gain" else -m
            i("in",m.shape[1],p["input_unit"]);o("out",m.shape[0],p["output_unit"],["in"])
        elif kind=="sum":
            fields(p,("signs","unit","width"),(),b)
            signs=array(p["signs"])
            if signs.ndim!=1 or not 1<=len(signs)<=128 or not np.isin(signs,[-1,1]).all(): raise ControlError("sum signs",b)
            names=[f"in{k}" for k in range(len(signs))]
            for name in names: i(name,p["width"],unit)
            o("out",p["width"],unit,names)
        elif kind in ("unit_delay","integrator"):
            fields(p,("initial","unit"),("input_unit",),b)
            x=array(p["initial"])
            if x.ndim!=1: raise ControlError("initial vector",b)
            units=channel_units(unit,len(x))
            if kind=="integrator":
                expected=tuple(derivative_unit(u) for u in units)
                provided=channel_units(p.get("input_unit",expected),len(x))
                if provided!=expected: raise ControlError("integrator input units must be state units per second",b,"UNIT_MISMATCH")
            else:
                provided=channel_units(p.get("input_unit",units),len(x))
                if provided!=units: raise ControlError("delay input/output units must agree",b,"UNIT_MISMATCH")
            states[b]=x;i("in",len(x),provided);o("out",len(x),units)
        elif kind=="saturation":
            fields(p,("min","max","unit"),(),b)
            lo,hi=array([p["min"],p["max"]],(2,))
            if lo>=hi: raise ControlError("bounds",b)
            i("in",1,unit);o("out",1,unit,["in"])
        elif kind=="plant":
            fields(p,("model_id","x0"),("process_covariance",),b)
            if p["model_id"] not in models: raise ControlError("unknown plant model",b)
            s,m=models[p["model_id"]]
            if s.domain=="discrete" and not np.isclose(s.sample_s,config.sample_s,rtol=1e-12,atol=0): raise ControlError("clock mismatch",b,"DOMAIN_MISMATCH")
            sd=discretize(s,config.sample_s) if s.domain=="continuous" else s
            states[b]=array(p["x0"],(s.n,));runtime[b]=(s,sd)
            if "process_covariance" in p:
                from .analysis import covariance
                if s.domain!="discrete" or not s.n: raise ControlError("process covariance is per discrete tick",b)
                covariance(p["process_covariance"],s.n)
            def units_for(name,width):
                return [x["unit"] for x in m[name]] if name in m else ["1"]*width
            i("in",s.m,units_for("inputs",s.m));o("out",s.p,units_for("outputs",s.p),["in"] if np.any(s.D) else [])
            if s.n: o("x",s.n,units_for("states",s.n))
        elif kind in ("pendulum","unicycle"):
            fields(p,("x0",),("parameters",),b)
            n,m=(2,1) if kind=="pendulum" else (3,2)
            x=array(p["x0"],(n,));args=p.get("parameters",{})
            f=pendulum if kind=="pendulum" else unicycle
            try: f(x,np.zeros(m),**args)
            except TypeError as e: raise ControlError(str(e),b) from e
            if config.solver=="zoh": raise ControlError("nonlinear plant requires explicit RK solver",b)
            states[b]=x;runtime[b]=(f,args)
            i("in",m,"N*m" if kind=="pendulum" else ["m/s","rad/s"]);o("out",n,["rad","rad/s"] if kind=="pendulum" else ["m","m","rad"])
        elif kind=="pid":
            fields(p,("kp","ki"),("kd","tau_f","beta","umin","umax","kaw","antiwindup","unit","output_unit","initial_I","initial_d","initial_y"),b)
            runtime[b]=PID(**{k:v for k,v in p.items() if k not in ("unit","output_unit","initial_I","initial_d","initial_y")})
            states[b]=(float(array(p.get("initial_I",0.),())),float(array(p.get("initial_d",0.),())),None if "initial_y" not in p else float(array(p["initial_y"],())))
            i("r",1,unit);i("y",1,unit)
            for name in ("out","raw","I","d","saturation"): o(name,1,"1" if name=="saturation" else derivative_unit(unit) if name=="d" else p.get("output_unit",unit),["r","y"])
        elif kind=="observer":
            fields(p,("model_id","x0","L"),(),b)
            if p["model_id"] not in models: raise ControlError("unknown observer model",b)
            s,m=models[p["model_id"]]
            if not s.n or s.domain!="discrete" or not np.isclose(s.sample_s,config.sample_s,rtol=1e-12,atol=0): raise ControlError("observer requires a dynamic same-clock discrete model",b)
            L=array(p["L"],(s.n,s.p));states[b]=array(p["x0"],(s.n,));runtime[b]=(s,L)
            def units_for(key,width): return [v["unit"] for v in m[key]] if key in m else ["1"]*width
            i("u",s.m,units_for("inputs",s.m));i("y",s.p,units_for("outputs",s.p));o("out",s.n,units_for("states",s.n))
        elif kind=="kalman":
            fields(p,("model_id","x0","P","Q","R"),("missing_ticks",),b)
            missing=p.get("missing_ticks",[])
            if not isinstance(missing,list) or any(type(k) is not int or k<0 or k>=1_000_000 for k in missing) or len(set(missing))!=len(missing): raise ControlError("invalid missing measurement ticks",b)
            if p["model_id"] not in models: raise ControlError("unknown estimator model",b)
            s,m=models[p["model_id"]]
            if any(v["unit"]!="1" for key in ("states","inputs","outputs") for v in m.get(key,[])):
                raise ControlError("Kalman graph currently requires normalized dimensionless channels",b,"UNIT_MISMATCH")
            if not s.n or s.domain!="discrete" or np.any(s.D) or not np.isclose(s.sample_s,config.sample_s,rtol=1e-12,atol=0): raise ControlError("Kalman requires same-clock discrete D=0",b)
            from .analysis import covariance
            states[b]=(array(p["x0"],(s.n,)),covariance(p["P"],s.n),np.zeros(s.m))
            runtime[b]=(s,covariance(p["Q"],s.n),covariance(p["R"],s.p,True))
            i("u",s.m,"1");i("y",s.p,"1")
            o("out",s.n,"1",["y"]);o("variance",s.n,"1",["y"])
            o("innovation",s.p,"1",["y"]);o("nis",1,"1",["y"]);o("measurement_valid",1,"1",["y"])
        else: raise ControlError("unsupported block",b,"UNSUPPORTED_MODEL")
    if ports_only: return ins,outs
    links={}
    if not isinstance(g["edges"],list) or len(g["edges"])>64000: raise ControlError("edge count")
    for e in g["edges"]:
        fields(e,("from","to"))
        a,b=e["from"],e["to"]
        if not isinstance(a,str) or not isinstance(b,str) or a not in outs or b not in ins or b in links: raise ControlError("invalid or duplicate edge",str(e))
        if outs[a]!=ins[b]: raise ControlError("port shape/unit mismatch",b,"UNIT_MISMATCH")
        links[b]=a
    if not allow_incomplete and set(links)!=set(ins): raise ControlError("missing inputs: "+str(sorted(set(ins)-set(links))))
    dag={a:sorted(links[i] for i in ds if i in links) for a,ds in sorted(deps.items())}
    try: order=tuple(TopologicalSorter(dag).static_order())
    except CycleError as e: raise ControlError(str(e.args[1]),"graph","ALGEBRAIC_LOOP") from e
    probes=g["probes"]
    if not isinstance(probes,list) or any(not isinstance(p,str) or p not in outs for p in probes) or len(set(probes))!=len(probes): raise ControlError("invalid probes")
    return blocks,outs,links,states,runtime,order,probes

def describe_ports(project):
    return _compile(project,RunConfig(**project.as_dict()['run']),ports_only=True)

def validate_draft(project):
    _compile(project,RunConfig(**project.as_dict()['run']),allow_incomplete=True)

def compile_graph(project):
    if not isinstance(project,Project): raise ControlError("Project required")
    _compile(project,RunConfig(**project.as_dict()["run"]))
    return CompiledPlan(project)

def validate(project):
    try: compile_graph(project);return ()
    except ControlError as e: return (e.diagnostic,)

def simulate(plan,config=None,progress=None,cancel=None):
    if isinstance(plan,Project): plan=compile_graph(plan)
    project=plan.project;config=config or RunConfig(**project.as_dict()["run"])
    blocks,outs,links,states,runtime,order,probes=_compile(project,config)
    h=config.sample_s
    selected=sorted(set(probes)|{p for p in outs if p.endswith(".x")})
    count_expected=tick_count(h,config.duration_s)
    elements=count_expected*(1+sum(outs[p][0] for p in selected))
    if elements>20_000_000 or 16*elements>320_000_000: raise ControlError("result allocation preflight limit",code="RESOURCE_LIMIT")
    t=time_grid(h,config.duration_s)
    records={p:np.empty((len(t),outs[p][0])) for p in selected}
    rng={}
    for b,(kind,p) in blocks.items():
        if kind=="seeded_noise" or (kind=="plant" and "process_covariance" in p):
            key=int.from_bytes(hashlib.sha256((b if kind=="seeded_noise" else "process:"+b).encode()).digest()[:8],"little")
            rng[b]=np.random.default_rng(np.random.SeedSequence([config.seed,key]))
    count=0;diagnostics=[];complete=True
    for k,now in enumerate(t):
        if cancel and cancel(): complete=False;diagnostics.append("CANCELLED");break
        values={};nexts={};pid_cache={};kalman_cache={}
        def get(b,name): return values[links[b+"."+name]]
        try:
            for port in order:
                b,name=port.split(".");kind,p=blocks[b]
                if kind=="constant": v=np.atleast_1d(p["value"])
                elif kind=="step": v=[p["after"] if k>=round(p["time_s"]/h) else p["before"]]
                elif kind=="ramp": v=[p.get("offset",0)+p["slope"]*now]
                elif kind=="sine": v=[p.get("offset",0)+p["amplitude"]*np.sin(p["omega"]*now+p.get("phase",0))]
                elif kind=="seeded_noise": v=[rng[b].normal(p.get("offset",0),p["std"])]
                elif kind in ("gain","state_feedback"): v=runtime[b]@get(b,"in")
                elif kind=="sum": v=sum(s*get(b,f"in{i}") for i,s in enumerate(p["signs"]))
                elif kind=="saturation": v=np.clip(get(b,"in"),p["min"],p["max"])
                elif kind in ("unit_delay","integrator","observer","pendulum","unicycle"): v=states[b]
                elif kind=="kalman":
                    s,Q,R=runtime[b]
                    if b not in kalman_cache:
                        x,P,prev=states[b]
                        if k: x,P=kalman_predict(s,x,P,prev,Q)
                        valid=k not in p.get("missing_ticks",[])
                        x,P,innovation,nis=kalman_correct(s,x,P,get(b,"y") if valid else None,np.zeros(s.m),R)
                        kalman_cache[b]=(x,P,innovation if valid else np.zeros(s.p),nis if valid else 0.,valid)
                    x,P,innovation,nis,valid=kalman_cache[b]
                    v={"out":x,"variance":np.diag(P),"innovation":innovation,"nis":[nis],"measurement_valid":[float(valid)]}[name]
                elif kind=="plant":
                    s,_=runtime[b];v=states[b] if name=="x" else s.C@states[b]+(s.D@get(b,"in") if np.any(s.D) else 0)
                elif kind=="pid":
                    if b not in pid_cache: pid_cache[b]=runtime[b].tick(get(b,"r")[0],get(b,"y")[0],h,states[b],advance=k+1<len(t))
                    u,ns,dbg=pid_cache[b];v=[u if name=="out" else dbg[name]];nexts[b]=ns
                values[port]=array(v,(outs[port][0],),port)
            for p in selected: records[p][k]=values[p]
            count=k+1
            if k+1==len(t): break
            for b,(kind,p) in sorted(blocks.items()):
                if kind=="unit_delay": nexts[b]=get(b,"in")
                elif kind=="integrator": nexts[b]=array(states[b]+h*get(b,"in"))
                elif kind=="plant":
                    _,s=runtime[b]
                    with np.errstate(over="ignore",invalid="ignore"):
                        nxt=s.A@states[b]+s.B@get(b,"in")
                    if "process_covariance" in p: nxt=nxt+rng[b].multivariate_normal(np.zeros(s.n),p["process_covariance"],check_valid="raise")
                    nexts[b]=array(nxt,path=b+".state")
                elif kind=="kalman":
                    x,P,*_=kalman_cache[b];nexts[b]=(x,P,get(b,"u"))
                elif kind=="observer":
                    s,L=runtime[b];nexts[b]=observer_step(s,states[b],get(b,"u"),get(b,"y"),L)
                elif kind in ("pendulum","unicycle"):
                    f,args=runtime[b];u=get(b,"in")
                    sol=solve_ivp(lambda _,x:f(x,u,**args),(0,h),states[b],method=config.solver,rtol=config.rtol,atol=config.atol_scale)
                    if not sol.success or sol.t[-1]!=h: raise ControlError("integration failed",b,"NUMERICAL_FAILURE")
                    nexts[b]=array(sol.y[:,-1])
            states.update(nexts)
        except (ControlError,FloatingPointError,OverflowError) as e:
            complete=False;diagnostics.append(str(e));break
        if progress and k%64==0: progress(k/(len(t)-1))
    from types import MappingProxyType
    data={p:records[p][:count].copy() for p in selected}
    ts=t[:count].copy();ts.setflags(write=False)
    for v in data.values(): v.setflags(write=False)
    return RunResult(ts,MappingProxyType(data),Project.from_dict({**project.as_dict(),"run":vars(config)}).digest,complete,tuple(diagnostics),config,MappingProxyType({p:outs[p][1][0] if len(set(outs[p][1]))==1 else outs[p][1] for p in selected}),Project.from_dict({**project.as_dict(),'run':vars(config)}),project.source_file_digest)
