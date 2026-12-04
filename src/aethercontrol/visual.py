"""Physical scene geometry from immutable recorded samples, not a second solver."""
import numpy as np
from scipy.integrate import cumulative_trapezoid
from .errors import ControlError

def descriptor(project):
    raw=project.as_dict().get("extensions",{}).get("aether.control.visual")
    if raw is None: return None
    if not isinstance(raw,dict) or raw.get("kind") not in ("pendulum","unicycle","spring","motor","tank") or not isinstance(raw.get("signal"),str):
        raise ControlError("invalid physical scene descriptor")
    if raw["kind"]=="pendulum":
        bid=raw["signal"].split(".")[0]
        block=next((b for b in project.as_dict()["graph"]["blocks"] if b["id"]==bid and b["kind"]=="pendulum"),None)
        if block is None: raise ControlError("physical scene must reference pendulum block")
        raw={**raw,"length_m":block["params"].get("parameters",{}).get("l",1.)}
    return raw

def interpolate(time,values,t):
    if not len(time) or not time[0]<=t<=time[-1]: raise ControlError("frame outside recorded data")
    return np.array([np.interp(t,time,values[:,j]) for j in range(values.shape[1])])

def pendulum_geometry(theta,length):
    return float(length*np.sin(theta)),float(-length*np.cos(theta))

def scene_data(time,arrays,desc,t):
    if desc is None or desc["signal"] not in arrays: return None
    values=arrays[desc["signal"]];x=interpolate(time,values,t);kind=desc["kind"]
    if kind=="pendulum":
        length=float(desc.get("length_m",1.))
        if length<=0 or len(x)!=2: raise ControlError("invalid pendulum geometry")
        return {"kind":kind,"bob":pendulum_geometry(x[0],length),"length":length,"state":x}
    if kind=="unicycle":
        if len(x)!=3: raise ControlError("invalid pose geometry")
        return {"kind":kind,"state":x,"path":values[time<=t,:2],"bounds":values[:,:2]}
    if kind=="motor":
        idx=int(desc.get("omega_index",1))
        theta=cumulative_trapezoid(values[:,idx],time,initial=0)
        return {"kind":kind,"state":x,"angle":float(np.interp(t,time,theta))}
    return {"kind":kind,"state":x,"bound":float(max(1,np.max(abs(values[:,0]))))}

def draw_scene(ax,time,arrays,desc,t):
    from matplotlib.patches import Circle,Polygon,Rectangle
    ax.clear();ax.set_facecolor("#172638")
    data=scene_data(time,arrays,desc,t)
    if data is None:
        ax.text(.5,.5,"No physical scene declared",ha="center",va="center",transform=ax.transAxes,color="white");ax.set_axis_off();return
    kind=data["kind"];x=data["state"];ax.set_title(f"{kind.title()}  |  t = {t:.3f} s",color="#e2ecf4")
    ax.set_aspect("equal",adjustable="box")
    if kind=="pendulum":
        l=data["length"];bx,by=data["bob"]
        ax.plot([0,bx],[0,by],color="#8bd3e6",lw=4);ax.add_patch(Circle((bx,by),.09*l,color="#f3b35b"))
        ax.add_patch(Circle((0,0),.035*l,color="white"));ax.set(xlim=(-1.2*l,1.2*l),ylim=(-1.2*l,1.2*l),xlabel="x (m)",ylabel="y (m)")
    elif kind=="unicycle":
        path=data["path"];bounds=data["bounds"];q=x[2];center=x[:2]
        ax.plot(path[:,0],path[:,1],color="#5ab5c5",lw=2)
        scale=max(1.,np.ptp(bounds[:,0]),np.ptp(bounds[:,1]));size=.035*scale
        shape=np.array([[1.5,0],[-1,-.8],[-1,.8]])*size
        R=np.array([[np.cos(q),-np.sin(q)],[np.sin(q),np.cos(q)]])
        ax.add_patch(Polygon(shape@R.T+center,closed=True,color="#f3b35b"))
        lo=bounds.min(axis=0)-.12*scale;hi=bounds.max(axis=0)+.12*scale
        ax.set(xlim=(lo[0],hi[0]),ylim=(lo[1],hi[1]),xlabel="x (m)",ylabel="y (m)")
    elif kind=="motor":
        a=data["angle"];ax.add_patch(Circle((0,0),.8,fill=False,color="#8bd3e6",lw=4));ax.add_patch(Circle((0,0),.45,color="#496579"))
        ax.plot([0,.72*np.cos(a)],[0,.72*np.sin(a)],color="#f3b35b",lw=6)
        ax.set(xlim=(-1,1),ylim=(-1,1));ax.set_axis_off()
    elif kind=="spring":
        b=data["bound"];end=1.5*b+x[0]
        xx=np.linspace(-2*b,end,15);yy=np.zeros(15);yy[1:-1:2]=.12*b;yy[2:-1:2]=-.12*b
        ax.plot(xx,yy,color="#8bd3e6",lw=2);ax.add_patch(Rectangle((end,-.3*b),.55*b,.6*b,color="#f3b35b"))
        ax.set(xlim=(-2.2*b,3.3*b),ylim=(-.8*b,.8*b),xlabel="Displacement (m)");ax.set_yticks([])
    elif kind=="tank":
        b=data["bound"];h=x[0]
        ax.add_patch(Rectangle((0,-b),1,2*b,fill=False,edgecolor="#8bd3e6",lw=2))
        ax.add_patch(Rectangle((.02,min(0,h)),.96,abs(h),color="#5ab5c5"));ax.axhline(0,color="white",lw=.8)
        ax.set(xlim=(-.2,1.2),ylim=(-1.1*b,1.1*b),ylabel="Normalized level deviation");ax.set_xticks([])
    ax.tick_params(colors="#b9cddd",labelsize=8);ax.xaxis.label.set_color("#b9cddd");ax.yaxis.label.set_color("#b9cddd")
    for spine in ax.spines.values(): spine.set_color("#456477")
