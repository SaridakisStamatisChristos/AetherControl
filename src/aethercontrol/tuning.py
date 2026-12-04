"""Bounded deterministic PID grid tuning for a single SISO feedback plant."""
from itertools import product
import numpy as np
from .errors import ControlError
from .schema import Project,parse_model
from .graph import simulate
from .analysis import discretize
from .controllers import PID
from .metrics import response_metrics

def local_pid_poles(model,pid,h):
    s=discretize(model,h) if model.domain=="continuous" else model
    if (s.m,s.p)!=(1,1) or np.any(s.D) or pid.ki<=0:
        raise ControlError("tuning requires strictly proper SISO and positive Ki")
    n=s.n;nd=2 if pid.kd else 0
    def advance(q):
        x=q[:n];I=q[n];y=float((s.C@x)[0])
        if nd:
            a=np.exp(-h/pid.tau_f);d=a*q[n+1]+(1-a)*(y-q[n+2])/h
        else: d=0
        u=-pid.kp*y+I-pid.kd*d
        result=np.r_[s.A@x+s.B[:,0]*u,I-h*pid.ki*y]
        return np.r_[result,d,y] if nd else result
    matrix=np.column_stack([advance(q) for q in np.eye(n+1+nd)])
    return np.linalg.eigvals(matrix)

def tune_pid(project,pid_id,plant_id,kp_values,ki_values,kd_values=(0,),weights=(1.,.01,1.),max_abs=1e6,cancel=None,progress=None):
    if len(weights)!=3 or not np.isfinite(weights).all() or min(weights)<0 or not any(weights) or not np.isfinite(max_abs) or max_abs<=0: raise ControlError("invalid tuning objective")
    grids=[list(v) for v in (kp_values,ki_values,kd_values)]
    count=int(np.prod([len(v) for v in grids]))
    if not 1<=count<=100: raise ControlError("tuning grid limit")
    d=project.as_dict();g=d["graph"];blocks={b["id"]:b for b in g["blocks"]}
    if pid_id not in blocks or plant_id not in blocks or blocks[pid_id]["kind"]!="pid" or blocks[plant_id]["kind"]!="plant": raise ControlError("invalid tuning topology")
    edges={e["to"]:e["from"] for e in g["edges"]}
    if edges.get(pid_id+".y")!=plant_id+".out" or edges.get(plant_id+".in")!=pid_id+".out": raise ControlError("direct negative feedback loop required")
    reference=edges.get(pid_id+".r");actuator=pid_id+".out";response=plant_id+".out"
    if reference is None or any(n not in g["probes"] for n in (reference,actuator,response)): raise ControlError("required tuning probes missing")
    source=blocks[reference.split(".")[0]]
    if source["kind"]!="step": raise ControlError("step reference required")
    before=source["params"]["before"]
    model=next(m for m in d["models"] if m["id"]==blocks[plant_id]["params"]["model_id"]);s=parse_model(model)
    h=d["run"]["sample_s"];trials=[]
    for i,(kp,ki,kd) in enumerate(product(*grids)):
        if cancel and cancel(): break
        q=project.as_dict();b=next(b for b in q["graph"]["blocks"] if b["id"]==pid_id)
        b["params"].update(kp=float(kp),ki=float(ki),kd=float(kd))
        row={"kp":float(kp),"ki":float(ki),"kd":float(kd),"score":None}
        try:
            p=PID(**{k:v for k,v in b["params"].items() if k not in ("unit","output_unit","initial_I","initial_d","initial_y")})
            poles=local_pid_poles(s,p,h);rho=float(np.max(abs(poles)))
        except (ControlError,ValueError,np.linalg.LinAlgError) as e:
            row.update(status="invalid_trial",diagnostic=str(e));trials.append(row)
            if progress: progress((i+1)/count)
            continue
        row["local_unsaturated_radius"]=rho
        if rho>=1-1e-9: row["status"]="local_unsaturated_unstable_or_boundary"
        else:
            result=simulate(Project.from_dict(q),cancel=cancel)
            if not result.complete: row["status"]="incomplete"
            elif any(np.max(abs(a))>max_abs for a in result.arrays.values()): row["status"]="observed_bound_exceeded"
            else:
                y,r,u=[result.arrays[n][:,0] for n in (response,reference,actuator)]
                m=response_metrics(result.time_s,y,r,u,before)
                sat=float(np.mean((u<=p.umin)|(u>=p.umax)))
                row.update(status="finite_window_feasible",metrics=m,saturation_fraction=sat,score=float(weights[0]*m["IAE"]+weights[1]*m["effort"]+weights[2]*sat))
        trials.append(row)
        if progress: progress((i+1)/count)
    candidates=[x for x in trials if x["score"] is not None]
    return {"trials":trials,"winner":min(candidates,key=lambda x:x["score"]) if candidates else None,"complete":len(trials)==count,"weights":list(weights),"limitation":"Local unsaturated poles plus observed finite-window metrics, not nonlinear stability certification."}
