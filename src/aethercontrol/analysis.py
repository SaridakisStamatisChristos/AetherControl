"""Numerical analysis; no GUI dependencies."""
from dataclasses import dataclass
import numpy as np
from scipy import linalg, signal, optimize
from .models import StateSpace, TransferFunction, array, positive
from .errors import ControlError

def ss(model):
    return model.to_ss() if isinstance(model,TransferFunction) else model

def discretize(model, sample_s, method="zoh"):
    s=ss(model); h=positive(sample_s,"sample_s")
    if s.domain!="continuous": raise ControlError("already discrete",code="DOMAIN_MISMATCH")
    if method not in ("zoh","bilinear"): raise ControlError("unsupported discretization")
    if s.n==0: return StateSpace(s.A,s.B,s.C,s.D,"discrete",h)
    if method=="zoh":
        q=np.zeros((s.n+s.m,s.n+s.m));q[:s.n,:s.n]=s.A;q[:s.n,s.n:]=s.B
        with np.errstate(over="ignore",invalid="ignore"):
            e=linalg.expm(h*q)
        if not np.isfinite(e).all(): raise ControlError("nonfinite matrix exponential",code="NUMERICAL_FAILURE")
        return StateSpace(e[:s.n,:s.n],e[:s.n,s.n:],s.C,s.D,"discrete",h)
    a,b,c,d,_=signal.cont2discrete((s.A,s.B,s.C,s.D),h,method=method)
    return StateSpace(a,b,c,d,"discrete",h)

def tick_count(sample_s,duration_s):
    h=positive(sample_s,"sample_s");t=positive(duration_s,"duration_s",True)
    n=t/h
    if not np.isfinite(n) or n>999999: raise ControlError("sample limit",code="RESOURCE_LIMIT")
    if abs(n-round(n))>1e-9: raise ControlError("duration must be integral ticks")
    return round(n)+1

def time_grid(sample_s,duration_s):
    return np.arange(tick_count(sample_s,duration_s),dtype=float)*sample_s

def forced_response(model,t,u,x0=None):
    s=ss(model);t=array(t);u=array(u)
    if t.ndim!=1 or not len(t) or t[0]!=0 or u.shape!=(len(t),s.m):
        raise ControlError("time/input shape")
    if len(t)>1:
        h=t[1]-t[0]
        if h<=0 or not np.allclose(t,np.arange(len(t))*h,rtol=0,atol=1e-9*h): raise ControlError("uniform positive time required")
    else: h=s.sample_s or 1.
    d=discretize(s,h) if s.domain=="continuous" else s
    if s.domain=="discrete" and not np.isclose(h,s.sample_s,rtol=1e-12,atol=0): raise ControlError("clock mismatch")
    if len(t)*(1+s.n+s.p+s.m)>20_000_000: raise ControlError("array limit",code="RESOURCE_LIMIT")
    x=np.zeros(s.n) if x0 is None else array(x0,(s.n,))
    xs=np.empty((len(t),s.n));ys=np.empty((len(t),s.p))
    for k in range(len(t)):
        xs[k]=x;ys[k]=s.C@x+s.D@u[k]
        if k+1<len(t): x=d.A@x+d.B@u[k]
        if not np.isfinite(ys[k]).all() or not np.isfinite(x).all(): raise ControlError("nonfinite response",code="NUMERICAL_FAILURE")
    return xs,ys

def step_response(model,t,channel=0):
    s=ss(model);t=array(t)
    if t.ndim!=1 or not len(t) or type(channel) is not int or not 0<=channel<s.m: raise ControlError("invalid time or input channel")
    if len(t)*s.m>20_000_000: raise ControlError("input allocation limit",code="RESOURCE_LIMIT")
    u=np.zeros((len(t),s.m));u[:,channel]=1.
    return forced_response(s,t,u)[1]

def impulse_response(model,t,channel=0):
    s=ss(model);t=array(t)
    if t.ndim!=1 or not len(t) or type(channel) is not int or not 0<=channel<s.m: raise ControlError("invalid time or input channel")
    if len(t)*s.m>20_000_000: raise ControlError("input allocation limit",code="RESOURCE_LIMIT")
    u=np.zeros((len(t),s.m))
    if s.domain=="continuous":
        return forced_response(s,t,u,s.B[:,channel])[1],s.D[:,channel]
    u[0,channel]=1.
    return forced_response(s,t,u)[1],None

def frequency_response(model,omega):
    s=ss(model);w=array(omega)
    if w.ndim!=1 or not len(w) or np.any(w<0) or (s.domain=="discrete" and np.any(w>np.pi/s.sample_s)):
        raise ControlError("frequency outside domain")
    if len(w)*s.p*s.m>2_000_000: raise ControlError("frequency allocation limit",code="RESOURCE_LIMIT")
    g=np.empty((len(w),s.p,s.m),complex);valid=np.ones(len(w),bool)
    for i,f in enumerate(w):
        z=1j*f if s.domain=="continuous" else np.exp(1j*f*s.sample_s)
        try:
            g[i]=s.C@np.linalg.solve(z*np.eye(s.n)-s.A,s.B)+s.D if s.n else s.D
            if not np.isfinite(g[i]).all(): raise np.linalg.LinAlgError()
        except np.linalg.LinAlgError:
            g[i]=np.nan;valid[i]=False
    with np.errstate(divide="ignore",invalid="ignore"):
        db=20*np.log10(abs(g))
    singular=np.full((len(w),min(s.p,s.m)),np.nan)
    singular[valid]=np.linalg.svd(g[valid],compute_uv=False)
    nonzero=valid[:,None,None] & (abs(g)>0)
    phase=np.where(nonzero,np.angle(g,deg=True),np.nan)
    return {"omega":w,"complex":g,"db":db,"phase_deg":phase,"valid":valid,"magnitude_nonzero":nonzero,"singular_values":singular}

def stability(model):
    s=ss(model);p=np.linalg.eigvals(s.A);eps=1e-9*max(1.,np.linalg.norm(s.A,2) if s.n else 0.)
    a=p.real if s.domain=="continuous" else abs(p)-1
    state="unstable" if np.any(a>eps) else ("boundary_or_uncertain" if np.any(a>=-eps) else "stable")
    cond=float(np.linalg.cond(np.linalg.eig(s.A)[1])) if s.n else 1.
    if cond>1e10 and state=="stable": state="boundary_or_uncertain"
    return {"poles":p,"classification":state,"boundary":eps,"eigenvector_condition":cond}

def ranks(model):
    s=ss(model)
    if not s.n: return {"controllability":0,"observability":0,"controllability_singular_values":np.empty(0),"observability_singular_values":np.empty(0)}
    c=np.hstack([np.linalg.matrix_power(s.A,k)@s.B for k in range(s.n)])
    o=np.vstack([s.C@np.linalg.matrix_power(s.A,k) for k in range(s.n)])
    result={}
    for name,m in [("controllability",c),("observability",o)]:
        if not np.isfinite(m).all(): raise ControlError("rank matrix overflow",code="NUMERICAL_FAILURE")
        v=np.linalg.svd(m,compute_uv=False); tol=max(m.shape)*np.finfo(float).eps*v[0]
        result[name]=int(np.sum(v>tol));result[name+"_singular_values"]=v;result[name+"_threshold"]=tol
        result[name+"_condition"]=float(v[0]/v[-1]) if v[-1]>0 else float("inf")
    return result

def covariance(x,n,strict=False):
    if n<1: raise ControlError("covariance requires at least one channel")
    x=array(x,(n,n))
    tol=1e-12*max(1.,np.linalg.norm(x,2))
    if not np.allclose(x,x.T,rtol=0,atol=tol): raise ControlError("covariance must be symmetric")
    e=np.linalg.eigvalsh((x+x.T)/2)
    if (strict and e[0]<=0) or e[0]<-tol: raise ControlError("invalid definiteness")
    return (x+x.T)/2

@dataclass(frozen=True)
class DesignResult:
    gain: object
    poles: object
    residual: float
    P: object=None

def lqr(model,Q,R):
    s=ss(model)
    if not s.n: raise ControlError("dynamic system required")
    q=covariance(Q,s.n);r=covariance(R,s.m,True)
    a,b=s.A,s.B
    try:
        if s.domain=="continuous":
            p=linalg.solve_continuous_are(a,b,q,r);k=linalg.solve(r,b.T@p)
            e=a.T@p+p@a-p@b@k+q
            scale=max(1.,np.linalg.norm(a.T@p)+np.linalg.norm(p@a)+np.linalg.norm(p@b@k)+np.linalg.norm(q))
        else:
            p=linalg.solve_discrete_are(a,b,q,r);k=linalg.solve(r+b.T@p@b,b.T@p@a)
            e=a.T@p@a-p-a.T@p@b@k+q
            scale=max(1.,np.linalg.norm(a.T@p@a)+np.linalg.norm(p)+np.linalg.norm(a.T@p@b@k)+np.linalg.norm(q))
        covariance(p,s.n)
        residual=float(np.linalg.norm(e)/scale)
        closed=StateSpace(a-b@k,b,s.C,s.D,s.domain,s.sample_s)
        st=stability(closed)
        if residual>1e-8 or st["classification"]!="stable": raise ControlError("uncertain Riccati solution",code="NUMERICAL_FAILURE")
        return DesignResult(array(k),st["poles"],residual,array(p))
    except (ValueError,np.linalg.LinAlgError) as e:
        if isinstance(e,ControlError): raise
        raise ControlError(str(e),code="NUMERICAL_FAILURE") from e

def place_poles(model,desired):
    s=ss(model);p=np.asarray(desired,complex)
    if not s.n or p.shape!=(s.n,) or not np.isfinite(p).all(): raise ControlError("invalid desired poles")
    try:
        k=signal.place_poles(s.A,s.B,p).gain_matrix
        actual=np.linalg.eigvals(s.A-s.B@k)
        i,j=optimize.linear_sum_assignment(abs(actual[:,None]-p[None,:]))
        residual=float(np.max(abs(actual[i]-p[j])))
        if residual>1e-8*max(1.,max(abs(p))): raise ControlError("pole assignment residual",code="NUMERICAL_FAILURE")
        return DesignResult(array(k),actual,residual)
    except (ValueError,np.linalg.LinAlgError) as e:
        if isinstance(e,ControlError): raise
        raise ControlError(str(e),code="NUMERICAL_FAILURE") from e

def feedback(plant,controller,sign=-1):
    import control
    if sign not in (-1,1): raise ControlError("invalid feedback sign")
    def adapt(m):
        s=ss(m)
        return control.ss(s.A,s.B,s.C,s.D,dt=s.sample_s if s.domain=="discrete" else 0)
    p,c=ss(plant),ss(controller)
    if (p.domain,p.sample_s)!=(c.domain,c.sample_s): raise ControlError("clock mismatch",code="DOMAIN_MISMATCH")
    try: x=control.feedback(adapt(p)*adapt(c),1,sign=sign)
    except (ValueError,np.linalg.LinAlgError) as e: raise ControlError(str(e),code="INFEASIBLE") from e
    return StateSpace(x.A,x.B,x.C,x.D,p.domain,p.sample_s)

def root_locus(model,gains):
    import control
    s=ss(model)
    if (s.m,s.p)!=(1,1): raise ControlError("SISO required")
    g=array(gains)
    if g.ndim!=1 or np.any(g<0): raise ControlError("nonnegative gain grid required")
    x=control.ss(s.A,s.B,s.C,s.D,dt=s.sample_s if s.domain=="discrete" else 0)
    return control.root_locus_map(x,gains=g).loci

def zeros(model):
    import control
    s=ss(model)
    if (s.m,s.p)!=(1,1): raise ControlError("zeros require SISO in this release")
    if s.n==0: return np.empty(0,complex)
    return control.zeros(control.ss(s.A,s.B,s.C,s.D,dt=s.sample_s if s.domain=="discrete" else 0))

def margins(model,omega):
    """Report crossings found within the declared finite frequency grid; no global certificate."""
    s=ss(model)
    if (s.m,s.p)!=(1,1): raise ControlError("SISO margins only")
    w=array(omega)
    if w.ndim!=1 or len(w)<2 or np.any(np.diff(w)<=0): raise ControlError("strictly increasing grid required")
    response=frequency_response(s,w)
    g=response["complex"][:,0,0]
    valid=response["valid"] & (abs(g)>0)
    gain=[];phase=[];start=0
    def evaluate(f):
        q=frequency_response(s,[f])
        if not q["valid"][0]: raise ControlError("singular crossing")
        return q["complex"][0,0,0]
    def roots(a,b,fun):
        fa,fb=fun(a),fun(b)
        if fa==0: return a
        if fb==0: return b
        return optimize.brentq(fun,a,b) if fa*fb<0 else None
    def add_unique(dest,row):
        if not any(np.isclose(row["omega"],x["omega"],rtol=1e-10,atol=1e-12) for x in dest): dest.append(row)
    while start<len(w):
        while start<len(w) and not valid[start]: start+=1
        end=start
        while end<len(w) and valid[end]: end+=1
        if end-start>=2:
            ph=np.unwrap(np.angle(g[start:end]))
            for i in range(start,end-1):
                a,b=w[i:i+2];p0,p1=ph[i-start:i-start+2]
                try:
                    gc=roots(a,b,lambda f:abs(evaluate(f))-1)
                    if gc is not None:
                        raw=np.angle(evaluate(gc));approx=p0+(p1-p0)*(gc-a)/(b-a)
                        actual=raw+2*np.pi*round((approx-raw)/(2*np.pi))
                        add_unique(gain,{"omega":float(gc),"phase_margin_deg":float(180+np.degrees(actual))})
                    low,high=sorted((p0,p1))
                    for j in range(int(np.ceil((low/np.pi-1)/2)),int(np.floor((high/np.pi-1)/2))+1):
                        target=(2*j+1)*np.pi
                        def residual(f):
                            raw=np.angle(evaluate(f));approx=p0+(p1-p0)*(f-a)/(b-a)
                            return raw+2*np.pi*round((approx-raw)/(2*np.pi))-target
                        pc=roots(a,b,residual)
                        if pc is not None:
                            mag=abs(evaluate(pc))
                            if mag: add_unique(phase,{"omega":float(pc),"gain_margin":float(1/mag),"gain_margin_db":float(-20*np.log10(mag))})
                except (ControlError,ValueError): continue
        start=end+1
    return {"gain_crossings":gain,"phase_crossings":phase,"search_range_rad_s":[float(w[0]),float(w[-1])],"samples":len(w),"coverage":"sampled_bracket_search_only","global_complete":False}

def observer_gain(model,desired):
    s=ss(model)
    dual=StateSpace(s.A.T,s.C.T,s.B.T,s.D.T,s.domain,s.sample_s)
    design=place_poles(dual,desired)
    return DesignResult(array(design.gain.T),design.poles,design.residual)

def equilibrium(model,reference):
    s=ss(model);r=array(reference,(s.p,))
    A=s.A if s.domain=="continuous" else s.A-np.eye(s.n)
    M=np.block([[A,s.B],[s.C,s.D]])
    rhs=np.r_[np.zeros(s.n),r];v,*_=np.linalg.lstsq(M,rhs,rcond=None)
    residual=float(np.linalg.norm(M@v-rhs))
    if residual>1e-9*max(1.,np.linalg.norm(rhs)): raise ControlError("unattainable reference",code="INFEASIBLE")
    return {"state":v[:s.n],"input":v[s.n:],"residual":residual}


@dataclass(frozen=True)
class AnalysisResult:
    kind: str
    data: object
    assumptions: tuple

def analyze(model,request):
    """Headless public analysis dispatcher. Time in seconds; frequency in rad/s."""
    from types import MappingProxyType
    if not isinstance(request,dict) or not isinstance(request.get("kind"),str):
        raise ControlError("analysis request requires kind")
    kind=request["kind"];s=ss(model)
    if kind in ("step","impulse","initial","forced"):
        if "time_s" not in request: raise ControlError("time_s required")
        t=array(request["time_s"])
        channel=request.get("channel",0)
        if type(channel) is not int or not 0<=channel<s.m: raise ControlError("invalid input channel")
        if kind=="step": data={"time_s":t,"output":step_response(s,t,channel)}
        elif kind=="impulse":
            y,d=impulse_response(s,t,channel);data={"time_s":t,"output":y,"dirac_weight":d}
        else:
            if kind=="forced" and "input" not in request: raise ControlError("input required")
            if kind=="initial" and "x0" not in request: raise ControlError("x0 required")
            if t.ndim!=1: raise ControlError("time vector required")
            u=request["input"] if kind=="forced" else np.zeros((len(t),s.m))
            x,y=forced_response(s,t,u,request.get("x0"));data={"time_s":t,"state":x,"output":y}
        assumptions=("sample-before-update","held input","seconds",s.domain)
    elif kind in ("frequency","bode","margins"):
        if "omega" not in request: raise ControlError("omega required")
        data=margins(s,request["omega"]) if kind=="margins" else frequency_response(s,request["omega"])
        assumptions=("rad/s",s.domain,"finite sampled grid")
    elif kind=="poles": data=stability(s);assumptions=("internal state eigenvalues",s.domain)
    elif kind=="ranks": data=ranks(s);assumptions=("numerical SVD rank",s.domain)
    elif kind=="zeros": data={"zeros":zeros(s)};assumptions=("SISO",s.domain)
    else: raise ControlError("unsupported analysis kind",code="UNSUPPORTED_MODEL")
    def freeze(v):
        if isinstance(v,np.ndarray):
            v=v.copy();v.setflags(write=False);return v
        if isinstance(v,dict): return MappingProxyType({k:freeze(x) for k,x in v.items()})
        if isinstance(v,(list,tuple)): return tuple(freeze(x) for x in v)
        return v
    return AnalysisResult(kind,freeze(data),assumptions)

def interconnect(first,second,kind):
    """Series = second(first(u)); parallel = first(u)+second(u). Retains all states."""
    a,b=ss(first),ss(second)
    if (a.domain,a.sample_s)!=(b.domain,b.sample_s): raise ControlError("clock mismatch",code="DOMAIN_MISMATCH")
    if kind=="series":
        if a.p!=b.m: raise ControlError("series channel mismatch")
        A=np.block([[a.A,np.zeros((a.n,b.n))],[b.B@a.C,b.A]])
        B=np.vstack([a.B,b.B@a.D]);C=np.hstack([b.D@a.C,b.C]);D=b.D@a.D
    elif kind=="parallel":
        if (a.m,a.p)!=(b.m,b.p): raise ControlError("parallel channel mismatch")
        A=linalg.block_diag(a.A,b.A);B=np.vstack([a.B,b.B]);C=np.hstack([a.C,b.C]);D=a.D+b.D
    else: raise ControlError("unknown interconnection")
    return StateSpace(A,B,C,D,a.domain,a.sample_s)

def series(first,second): return interconnect(first,second,"series")
def parallel(first,second): return interconnect(first,second,"parallel")

def pbh(model):
    """Numerical PBH diagnostics at each internal eigenvalue."""
    s=ss(model);rows=[]
    for pole in np.linalg.eigvals(s.A):
        M=pole*np.eye(s.n)-s.A
        def rank(v):
            q=np.linalg.svd(v,compute_uv=False)
            tol=max(v.shape)*np.finfo(float).eps*q[0]
            return int(np.count_nonzero(q>tol))
        c=rank(np.hstack([M,s.B]));o=rank(np.vstack([M,s.C]))
        rows.append({"pole":complex(pole),"controllable":c==s.n,"observable":o==s.n})
    return rows

def sampled_closed_loop(model,K,sample_s):
    s=ss(model);d=discretize(s,sample_s) if s.domain=="continuous" else s
    if not np.isclose(d.sample_s,sample_s,rtol=1e-12,atol=0): raise ControlError("clock mismatch")
    K=array(K,(d.m,d.n))
    return stability(StateSpace(d.A-d.B@K,d.B,d.C-d.D@K,d.D,"discrete",d.sample_s))
