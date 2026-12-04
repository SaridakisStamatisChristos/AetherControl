"""Revision-linked scientific bundles and verified CPU video encoding."""
import csv
import hashlib
import json
import math
import os
import platform
import shutil
import subprocess
import tempfile
import uuid
import zipfile
from pathlib import Path
from importlib.metadata import version
import numpy as np
from .errors import ControlError
from .schema import canonical,unique,reject_constant,Project
from .visual import descriptor,draw_scene
from .metrics import response_metrics

def digest(path):
    with open(path,"rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()

def channel_label(units,name,i):
    u=units[name]
    return u if isinstance(u,str) else u[i]

def _figure(t,arrays,units,physical=False,size=(1280,720)):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    fig=Figure(figsize=(size[0]/100,size[1]/100),dpi=100,layout="constrained")
    FigureCanvasAgg(fig)
    ax=fig.add_subplot(122 if physical else 111)
    for name,y in arrays.items():
        for i,col in enumerate(y.T): ax.plot(t,col,label=f"{name}[{i}] ({channel_label(units,name,i)})",linewidth=1.5)
    ax.set_xlabel("Time (s)");ax.set_ylabel("Signal (see legend)");ax.grid(alpha=.25)
    if arrays: ax.legend(loc="best",fontsize=8)
    return fig,ax

def _video(t,arrays,units,path,desc=None,fps=30,size=(1280,720),cancel=None):
    if fps not in (24,30) or size not in ((1280,720),(1920,1080)): raise ControlError("unsupported video profile")
    ffmpeg=shutil.which("ffmpeg");ffprobe=shutil.which("ffprobe")
    if not ffmpeg or not ffprobe: raise ControlError("install FFmpeg and ffprobe",code="DEPENDENCY_UNAVAILABLE")
    if len(t)<2 or not 0<t[-1]<=120: raise ControlError("video duration must be in (0,120] seconds")
    frames=int(np.ceil(t[-1]*fps-1e-10))
    fig,ax=_figure(t,arrays,units,desc is not None,size);cursor=ax.axvline(0,color="black")
    scene=fig.add_subplot(121) if desc is not None else None
    encoder_list=subprocess.run([ffmpeg,"-hide_banner","-encoders"],capture_output=True,text=True,check=True,timeout=20).stdout
    codec="libx264" if "libx264" in encoder_list else "mpeg4" if "mpeg4" in encoder_list else None
    if not codec: raise ControlError("no supported encoder",code="DEPENDENCY_UNAVAILABLE")
    command=[ffmpeg,"-v","error","-nostdin","-f","rawvideo","-pix_fmt","rgba","-s",f"{size[0]}x{size[1]}","-r",str(fps),"-i","-","-c:v",codec,"-pix_fmt","yuv420p",str(path)]
    with tempfile.TemporaryFile() as err:
        proc=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=err)
        try:
            for i in range(frames):
                if cancel and cancel(): raise ControlError("encoding cancelled",code="CANCELLED")
                now=i/fps
                cursor.set_xdata([now]*2);ax.set_title(f"Recorded experiment — t = {now:.3f} s")
                if scene is not None: draw_scene(scene,t,arrays,desc,now)
                fig.canvas.draw()
                proc.stdin.write(memoryview(np.asarray(fig.canvas.buffer_rgba())).cast("B"))
            proc.stdin.close()
            if proc.wait(timeout=120)!=0:
                err.seek(0);raise ControlError(err.read(4096).decode(errors="replace"),code="NUMERICAL_FAILURE")
        except BaseException:
            if proc.poll() is None: proc.kill();proc.wait()
            if proc.stdin and not proc.stdin.closed:
                try: proc.stdin.close()
                except OSError: pass
            raise
    data=json.loads(subprocess.run([ffprobe,"-v","error","-count_frames","-select_streams","v:0","-show_streams","-of","json",str(path)],capture_output=True,text=True,check=True,timeout=60).stdout)
    stream=data["streams"][0]
    if int(stream["nb_read_frames"])!=frames or (stream["width"],stream["height"])!=size: raise ControlError("video frame verification failed",code="NUMERICAL_FAILURE")
    duration=float(stream.get("duration",frames/fps))
    if abs(duration-frames/fps)>1/fps: raise ControlError("video duration mismatch",code="NUMERICAL_FAILURE")
    subprocess.run([ffmpeg,"-v","error","-i",str(path),"-frames:v","1","-f","null","-"],check=True,timeout=30)
    build=subprocess.run([ffmpeg,"-version"],capture_output=True,text=True,check=True,timeout=20).stdout.splitlines()[0]
    return {"frames":frames,"fps":fps,"codec":codec,"size":list(size),"duration_s":duration,"encoder_build":build,"frame_time":"j/fps, final endpoint excluded","interpolation":"linear recorded samples"}

def _key(name):
    block,port=name.split(".")
    return "state__"+block if port=="x" else "signal__"+block+"__"+port

def _metadata_json(path,data):
    path.write_bytes(canonical(data))

def _write(t,arrays,units,out,formats,metadata,project=None,metrics=None,desc=None,fps=30,size=(1280,720),cancel=None):
    allowed={"csv","npz","json","svg","png","mp4"}
    if not set(formats)<=allowed: raise ControlError("unsupported export format")
    out=Path(out)
    if out.exists(): raise ControlError("output exists; choose new directory",code="RESOURCE_LIMIT")
    out.parent.mkdir(parents=True,exist_ok=True)
    temp=Path(tempfile.mkdtemp(prefix=".aether-",dir=out.parent))
    try:
        if cancel and cancel(): raise ControlError("export cancelled",code="CANCELLED")
        keys={name:_key(name) for name in arrays}
        if len(set(keys.values()))!=len(keys): raise ControlError("array key collision")
        np.savez_compressed(temp/"arrays.npz",time_s=t,**{keys[k]:v for k,v in arrays.items()})
        metadata["array_keys"]=keys
        if project is not None: (temp/"project.json").write_bytes(project._bytes)
        _metadata_json(temp/"metrics.json",metrics or {})
        _metadata_json(temp/"diagnostics.json",metadata.get("diagnostics",[]))
        if "csv" in formats:
            with (temp/"signals.csv").open("w",encoding="utf-8",newline="") as f:
                w=csv.writer(f);w.writerow(["time_s"]+[f"{name}[{i}] ({channel_label(units,name,i)})" for name,a in arrays.items() for i in range(a.shape[1])])
                for i,now in enumerate(t):
                    if cancel and i%256==0 and cancel(): raise ControlError("export cancelled",code="CANCELLED")
                    w.writerow([now]+[x for a in arrays.values() for x in a[i]])
        if set(formats)&{"svg","png"}:
            fig,_=_figure(t,arrays,units)
            for ext in set(formats)&{"svg","png"}:
                fig.savefig(temp/f"signals.{ext}")
        if "mp4" in formats:
            if not metadata.get("complete"): raise ControlError("video requires a complete run",code="NUMERICAL_FAILURE")
            metadata["video"]=_video(t,arrays,units,temp/"signals.mp4",desc,fps,size,cancel)
        metadata["units"]={k:list(v) if not isinstance(v,str) else v for k,v in units.items()}
        metadata["members"]={p.name:digest(p) for p in sorted(temp.iterdir())}
        _metadata_json(temp/"manifest.json",metadata)
        if cancel and cancel(): raise ControlError("export cancelled",code="CANCELLED")
        if out.exists(): raise ControlError("output created concurrently",code="RESOURCE_LIMIT")
        os.rename(temp,out)
    finally:
        if temp.exists(): shutil.rmtree(temp)
    return metadata

def run_metrics(result):
    spec=result.project_snapshot.as_dict().get("extensions",{}).get("aether.control.metrics")
    if not result.complete or len(result.time_s)<2 or spec is None: return {}
    if not isinstance(spec,dict): raise ControlError("invalid metrics descriptor")
    names=[spec[k] for k in ("response","reference","actuator")]
    if any(n not in result.arrays or result.arrays[n].shape[1]!=1 for n in names): raise ControlError("metrics require scalar recorded probes")
    y,r,u=[result.arrays[n][:,0] for n in names]
    return response_metrics(result.time_s,y,r,u,spec.get("reference_before"))

def export_run(result,out,formats=("npz","csv","json","svg","png"),fps=30,size=(1280,720),cancel=None):
    project=result.project_snapshot
    meta={"schema":"aether.control.run/1","run_id":str(uuid.uuid4()),"project_digest":result.project_digest,"source_file_digest":result.source_file_digest,"effective_file_digest":project.file_digest,"complete":result.complete,
          "diagnostics":list(result.diagnostics),"config":vars(result.config),"engine":version("aethercontrol"),
          "dependencies":{k:version(k) for k in ("numpy","scipy","control","matplotlib")},"platform":platform.platform(),"dtype":"float64",
          "blas":np.show_config(mode="dicts"),"threads":{k:os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")},
          "timebase":"integer ticks, outputs before state advance","visual":descriptor(project)}
    return _write(result.time_s,result.arrays,result.units,out,formats,meta,project,run_metrics(result),meta["visual"],fps,size,cancel)

def checked_json(path,limit=8*1024*1024):
    p=Path(path)
    if p.is_symlink() or p.stat().st_size>limit: raise ControlError("unsafe JSON file",code="RESOURCE_LIMIT")
    return json.loads(p.read_text(encoding="utf-8"),object_pairs_hook=unique,parse_constant=reject_constant)

def checked_npz(path,expected):
    from numpy.lib import format as fmt
    p=Path(path)
    if p.is_symlink(): raise ControlError("unsafe array symlink")
    with zipfile.ZipFile(p) as z:
        info=z.infolist()
        if len(info)>1000 or sum(i.file_size for i in info)>180_000_000 or set(i.filename for i in info)!={k+".npy" for k in expected} or len({i.filename for i in info})!=len(info):
            raise ControlError("unsafe array archive",code="RESOURCE_LIMIT")
        for i in info:
            # Float64 zero-filled scientific arrays compress extremely well; cap by absolute expansion and a generous ratio.
            if i.file_size>max(1_048_576,2000*max(1,i.compress_size)): raise ControlError("array compression ratio limit",code="RESOURCE_LIMIT")
            if "/" in i.filename or "\\" in i.filename or i.file_size<16: raise ControlError("unsafe array member")
            with z.open(i) as stream:
                ver=fmt.read_magic(stream)
                if ver==(1,0): shape,_,dtype=fmt.read_array_header_1_0(stream)
                elif ver==(2,0): shape,_,dtype=fmt.read_array_header_2_0(stream)
                else: raise ControlError("unsupported npy header")
                if dtype!=np.float64 or len(shape)>2 or math.prod(shape)>20_000_000 or stream.tell()+math.prod(shape)*dtype.itemsize!=i.file_size:
                    raise ControlError("invalid array header",code="RESOURCE_LIMIT")
    with np.load(p,allow_pickle=False) as data:
        return {k:data[k].copy() for k in expected}

def load_run(path):
    p=Path(path);meta=checked_json(p/"manifest.json")
    if meta.get("schema")!="aether.control.run/1": raise ControlError("unsupported run schema")
    members=meta.get("members")
    permitted={"arrays.npz","project.json","metrics.json","diagnostics.json","signals.csv","signals.svg","signals.png","signals.mp4"}
    if not isinstance(members,dict) or not {"arrays.npz","metrics.json","diagnostics.json"}<=members.keys() or not members.keys()<=permitted:
        raise ControlError("unsafe or incomplete run member list")
    for name,expected in members.items():
        member=p/name
        if member.is_symlink() or not member.is_file() or digest(member)!=expected: raise ControlError("run integrity failure",name)
    q=p/"arrays.npz"
    keys=meta["array_keys"]
    if not isinstance(keys,dict) or set(keys)!=set(meta["units"]) or any(_key(k)!=v for k,v in keys.items()) or len(set(keys.values()))!=len(keys): raise ControlError("invalid signal mapping")
    data=checked_npz(q,["time_s",*keys.values()])
    t=data.pop("time_s");arrays={k:data[v] for k,v in keys.items()}
    if t.ndim!=1 or not np.isfinite(t).all() or np.any(np.diff(t)<=0) or (len(t) and t[0]!=0): raise ControlError("invalid run data")
    if any(v.ndim!=2 or len(v)!=len(t) or v.dtype!=np.float64 or not np.isfinite(v).all() for v in arrays.values()): raise ControlError("invalid signal arrays")
    return t,arrays,meta

def export_saved(path,out,formats,fps=30,size=(1280,720),cancel=None):
    p=Path(path);t,arrays,meta=load_run(p)
    project=None
    if (p/"project.json").exists():
        if digest(p/"project.json")!=meta["members"]["project.json"]: raise ControlError("project integrity failure")
        project=Project.from_dict(checked_json(p/"project.json"))
        if project.digest!=meta["project_digest"]: raise ControlError("project revision mismatch")
    metrics=checked_json(p/"metrics.json") if (p/"metrics.json").exists() else {}
    meta.pop("video",None)
    return _write(t,arrays,meta["units"],out,formats,meta,project,metrics,meta.get("visual"),fps,size,cancel)
