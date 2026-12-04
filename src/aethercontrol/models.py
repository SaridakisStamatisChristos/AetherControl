"""Validated, explicitly clocked linear models and trusted nonlinear plants."""
from dataclasses import dataclass
import numpy as np
from .errors import ControlError

def _contains_bool(value):
    if isinstance(value,(list,tuple)): return any(_contains_bool(v) for v in value)
    return isinstance(value,(bool,np.bool_))

def array(value, shape=None, path="array"):
    try:
        raw = np.asarray(value)
        if raw.dtype.kind not in "iuf" or (isinstance(value,(tuple,list)) and _contains_bool(value)):
            raise ValueError("real numeric values required")
        a = np.array(raw, dtype=np.float64, copy=True)
    except (ValueError, TypeError, OverflowError) as e:
        raise ControlError(str(e), path) from e
    if shape is not None and a.shape != shape:
        raise ControlError(f"expected {shape}, got {a.shape}", path)
    if not np.isfinite(a).all():
        raise ControlError("nonfinite coefficient", path)
    a.setflags(write=False)
    return a

def positive(value, path, zero=False):
    a = array(value, (), path).item()
    if a < 0 or (a == 0 and not zero):
        raise ControlError("invalid nonpositive value", path)
    return a

@dataclass(frozen=True, eq=False)
class StateSpace:
    A: object
    B: object
    C: object
    D: object
    domain: str = "continuous"
    sample_s: float | None = None

    def __post_init__(self):
        a,b,c,d = [array(getattr(self,k), path=k) for k in "ABCD"]
        if any(x.ndim != 2 for x in (a,b,c,d)):
            raise ControlError("matrices must be two dimensional")
        n,m,p = a.shape[0], b.shape[1], c.shape[0]
        if n>128 or m>128 or p>128 or min(m,p)<1 or (a.shape,b.shape,c.shape,d.shape)!=((n,n),(n,m),(p,n),(p,m)):
            raise ControlError("invalid state-space dimensions or limits")
        if self.domain == "discrete":
            object.__setattr__(self,"sample_s",positive(self.sample_s,"sample_s"))
        elif self.domain != "continuous" or self.sample_s is not None:
            raise ControlError("explicit continuous/discrete domain required")
        for k,x in zip("ABCD",(a,b,c,d)):
            object.__setattr__(self,k,x)

    @property
    def n(self): return self.A.shape[0]
    @property
    def m(self): return self.B.shape[1]
    @property
    def p(self): return self.C.shape[0]

@dataclass(frozen=True, eq=False)
class TransferFunction:
    numerator: object
    denominator: object
    domain: str = "continuous"
    sample_s: float | None = None

    def __post_init__(self):
        b,a = array(self.numerator),array(self.denominator)
        if b.ndim!=1 or a.ndim!=1 or not b.size or not a.size:
            raise ControlError("nonempty polynomial vectors required")
        b = np.trim_zeros(b,"f")
        a = np.trim_zeros(a,"f")
        if a.size>129: raise ControlError("transfer order limit",code="RESOURCE_LIMIT")
        if not a.size or b.size>a.size:
            raise ControlError("zero denominator or improper transfer")
        if not b.size: b=np.zeros(1)
        if self.domain=="discrete":
            object.__setattr__(self,"sample_s",positive(self.sample_s,"sample_s"))
        elif self.domain!="continuous" or self.sample_s is not None:
            raise ControlError("invalid domain")
        with np.errstate(over="ignore", invalid="ignore"):
            object.__setattr__(self,"numerator",array(b/a[0]))
            object.__setattr__(self,"denominator",array(a/a[0]))

    def to_ss(self):
        if len(self.denominator)==1:
            return StateSpace(np.empty((0,0)),np.empty((0,1)),np.empty((1,0)),[[self.numerator[0]]],self.domain,self.sample_s)
        # Controllable companion realization: retain every nonzero numerator coefficient.
        n=len(self.denominator)-1
        coeff=np.pad(self.numerator,(n+1-len(self.numerator),0))
        a=np.zeros((n,n));a[0]=-self.denominator[1:]
        if n>1: a[1:,:-1]=np.eye(n-1)
        b=np.zeros((n,1));b[0,0]=1.
        c=(coeff[1:]-coeff[0]*self.denominator[1:]).reshape(1,n)
        return StateSpace(a,b,c,[[coeff[0]]],self.domain,self.sample_s)

def mass_spring(m=1., b=.2, k=1.):
    m=positive(m,"m"); b=positive(b,"b",True); k=positive(k,"k",True)
    return StateSpace([[0,1],[-k/m,-b/m]],[[0],[1/m]],[[1,0]],[[0]])

def motor(L=.5,R=1.,J=.1,b=.1,Ke=.1,Kt=.1):
    L=positive(L,"L");R=positive(R,"R");J=positive(J,"J");b=positive(b,"b",True)
    Ke=positive(Ke,"Ke",True);Kt=positive(Kt,"Kt",True)
    return StateSpace([[-R/L,-Ke/L],[Kt/J,-b/J]],[[1/L,0],[0,-1/J]],[[0,1]],[[0,0]])

def pendulum(x,u,m=1.,l=1.,g=9.81,b=.1):
    m=positive(m,"m");l=positive(l,"l");g=positive(g,"g",True);b=positive(b,"b",True)
    q,v=array(x,(2,));t=array(u,(1,))[0]
    return np.array([v,-g/l*np.sin(q)-b/(m*l*l)*v+t/(m*l*l)])

def unicycle(x,u):
    _,_,q=array(x,(3,));v,w=array(u,(2,))
    return np.array([v*np.cos(q),v*np.sin(q),w])

def thermal(tau=10.,gain=1.):
    """Linearized temperature deviation: dx/dt=(-x+gain*u)/tau."""
    tau=positive(tau,"tau");gain=array(gain,(),"gain").item()
    return StateSpace([[-1/tau]],[[gain/tau]],[[1]],[[0]])
