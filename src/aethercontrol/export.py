"""Portable evidence runs and CPU figure/video export."""
import csv
import hashlib
import json
import os
import platform
import shutil
import subprocess
import tempfile
from pathlib import Path
from importlib.metadata import version
import numpy as np
from .errors import ControlError
from .schema import canonical

def digest(path):
    with open(path,"rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()

def channel_label(units,name,i):
    u=units[name]
    return u if isinstance(u,str) else u[i]

def _figure(t,arrays,units):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    fig=Figure(figsize=(12.8,7.2),dpi=100,layout="constrained")
    FigureCanvasAgg(fig)
    ax=fig.add_subplot()
    for name,y in arrays.items():
        for i,col in enumerate(y.T): ax.plot(t,col,label=f"{name}[{i}] ({channel_label(units,name,i)})",linewidth=1.5)
    ax.set_xlabel("Time (s)");ax.set_ylabel("Signal (see legend)");ax.grid(alpha=.25)
    if arrays: ax.legend(loc="best",fontsize=8)
    return fig,ax

def _video(t,arrays,units,path,fps=30):
    ffmpeg=shutil.which("ffmpeg");ffprobe=shutil.which("ffprobe")
    if not ffmpeg or not ffprobe: raise ControlError("install FFmpeg and ffprobe",code="DEPENDENCY_UNAVAILABLE")
    if len(t)<2 or t[-1]>120: raise ControlError("video duration must be in (0,120] seconds")
    frames=int(np.ceil(t[-1]*fps-1e-10))
    fig,ax=_figure(t,arrays,units);cursor=ax.axvline(0,color="black")
    encoder_list=subprocess.run([ffmpeg,"-hide_banner","-encoders"],capture_output=True,text=True,check=True).stdout
    codec="libx264" if "libx264" in encoder_list else "mpeg4" if "mpeg4" in encoder_list else None
    if not codec: raise ControlError("no supported encoder",code="DEPENDENCY_UNAVAILABLE")
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(frames):
            cursor.set_xdata([i/fps]*2);ax.set_title(f"Recorded experiment — t = {i/fps:.3f} s")
            fig.savefig(Path(tmp)/f"{i:06d}.png")
        subprocess.run([ffmpeg,"-v","error","-nostdin","-framerate",str(fps),"-i",str(Path(tmp)/"%06d.png"),"-c:v",codec,"-pix_fmt","yuv420p",str(path)],check=True)
    data=json.loads(subprocess.run([ffprobe,"-v","error","-count_frames","-select_streams","v:0","-show_streams","-of","json",str(path)],capture_output=True,text=True,check=True).stdout)
    stream=data["streams"][0]
    if int(stream["nb_read_frames"])!=frames or (stream["width"],stream["height"])!=(1280,720): raise ControlError("video verification failed",code="NUMERICAL_FAILURE")
    subprocess.run([ffmpeg,"-v","error","-i",str(path),"-frames:v","1","-f","null","-"],check=True)
    return {"frames":frames,"fps":fps,"codec":codec,"size":[1280,720]}

def _write(t,arrays,units,out,formats,metadata):
    allowed={"csv","npz","json","svg","png","mp4"}
    if not set(formats)<=allowed: raise ControlError("unsupported export format")
    out=Path(out)
    if out.exists(): raise ControlError("output exists; choose new directory",code="RESOURCE_LIMIT")
    out.parent.mkdir(parents=True,exist_ok=True)
    temp=Path(tempfile.mkdtemp(prefix=".aether-",dir=out.parent))
    try:
        # Store exact data for every export bundle.
        np.savez_compressed(temp/"arrays.npz",time_s=t,**{k.replace(".","__"):v for k,v in arrays.items()})
        if "csv" in formats:
            with (temp/"signals.csv").open("w",encoding="utf-8",newline="") as f:
                w=csv.writer(f);w.writerow(["time_s"]+[f"{name}[{i}] ({channel_label(units,name,i)})" for name,a in arrays.items() for i in range(a.shape[1])])
                for i,now in enumerate(t): w.writerow([now]+[x for a in arrays.values() for x in a[i]])
        if set(formats)&{"svg","png"}:
            fig,_=_figure(t,arrays,units)
            for ext in set(formats)&{"svg","png"}: fig.savefig(temp/f"signals.{ext}")
        if "mp4" in formats:
            metadata["video"]=_video(t,arrays,units,temp/"signals.mp4")
        metadata["units"]=dict(units);metadata["members"]={p.name:digest(p) for p in sorted(temp.iterdir())}
        (temp/"manifest.json").write_bytes(canonical(metadata))
        if out.exists(): raise ControlError("output created concurrently",code="RESOURCE_LIMIT")
        os.rename(temp,out)
    finally:
        if temp.exists(): shutil.rmtree(temp)
    return metadata

def export_run(result,out,formats=("npz","csv","json","svg","png")):
    meta={"schema":"aether.control.run/1","project_digest":result.project_digest,"complete":result.complete,
          "diagnostics":list(result.diagnostics),"config":vars(result.config),"engine":version("aethercontrol"),
          "dependencies":{k:version(k) for k in ("numpy","scipy","control","matplotlib")},"platform":platform.platform(),"dtype":"float64"}
    return _write(result.time_s,result.arrays,result.units,out,formats,meta)

def load_run(path):
    import zipfile
    p=Path(path);m=p/"manifest.json"
    if m.stat().st_size>8*1024*1024: raise ControlError("manifest size limit")
    meta=json.loads(m.read_text(encoding="utf-8"))
    if meta.get("schema")!="aether.control.run/1": raise ControlError("unsupported run schema")
    q=p/"arrays.npz"
    if q.is_symlink() or digest(q)!=meta["members"]["arrays.npz"]: raise ControlError("run integrity failure")
    with zipfile.ZipFile(q) as z:
        info=z.infolist()
        if len(info)>1000 or sum(i.file_size for i in info)>180_000_000 or len({i.filename for i in info})!=len(info) or any("/" in i.filename or "\\" in i.filename or not i.filename.endswith(".npy") for i in info):
            raise ControlError("unsafe array archive",code="RESOURCE_LIMIT")
    with np.load(q,allow_pickle=False) as data:
        t=data["time_s"].copy()
        arrays={k.replace("__","."):data[k].copy() for k in data.files if k!="time_s"}
    if t.ndim!=1 or not np.isfinite(t).all() or np.any(np.diff(t)<=0) or set(arrays)!=set(meta["units"]): raise ControlError("invalid run data")
    if any(v.ndim!=2 or len(v)!=len(t) or v.dtype!=np.float64 or not np.isfinite(v).all() for v in arrays.values()): raise ControlError("invalid signal arrays")
    return t,arrays,meta

def export_saved(path,out,formats):
    t,arrays,meta=load_run(path)
    return _write(t,arrays,meta["units"],out,formats,meta)
