import argparse
import importlib.util
import json
import shutil
import platform
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path
from importlib.metadata import version
import numpy as np
from .schema import load_project,save_project,parse_model,canonical
from .graph import compile_graph,simulate
from .analysis import frequency_response,stability,ranks,lqr,place_poles,zeros,margins
from .export import export_run,export_saved
from .experiments import names,example
from .errors import ControlError
from .metrics import sweep
from .exchange import export_timeseries,import_exchange
from .tuning import tune_pid

def serial(x):
    if isinstance(x,np.ndarray): return serial(x.tolist())
    if isinstance(x,complex): return [serial(x.real),serial(x.imag)]
    if isinstance(x,float) and not np.isfinite(x): return None
    if isinstance(x,np.generic): return serial(x.item())
    if isinstance(x,dict): return {k:serial(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)): return [serial(v) for v in x]
    return x

def parser():
    p=argparse.ArgumentParser(prog="aethercontrol");s=p.add_subparsers(dest="command",required=True)
    q=s.add_parser("doctor");q.add_argument("--json",action="store_true")
    q=s.add_parser("examples");q.add_argument("action",choices=["list","copy"]);q.add_argument("name",nargs="?");q.add_argument("--out")
    q=s.add_parser("validate");q.add_argument("project");q.add_argument("--json",action="store_true")
    for cmd in ("simulate","analyze","design","sweep"):
        q=s.add_parser(cmd);q.add_argument("project");q.add_argument("--out",required=True)
        if cmd in ("analyze","design"): q.add_argument("--model",required=True)
        if cmd=="simulate": q.add_argument("--seed",type=int)
        if cmd=="analyze": q.add_argument("--kind",choices=["bode","poles","ranks","margins","zeros"],required=True)
        if cmd=="design": q.add_argument("--method",choices=["lqr","place_poles"],required=True);q.add_argument("--config",required=True)
        if cmd=="sweep": q.add_argument("--parameter",required=True);q.add_argument("--values",required=True)
    q=s.add_parser("export");q.add_argument("run");q.add_argument("--format",required=True);q.add_argument("--out",required=True);q.add_argument("--fps",type=int,choices=[24,30],default=30);q.add_argument("--resolution",choices=["720p","1080p"],default="720p")
    q=s.add_parser("tune");q.add_argument("project");q.add_argument("--pid",required=True);q.add_argument("--plant",required=True);q.add_argument("--config",required=True);q.add_argument("--out",required=True)
    q=s.add_parser("exchange");q.add_argument("project");q.add_argument("--out",required=True);q.add_argument("--frame",required=True)
    q=s.add_parser("inspect-exchange");q.add_argument("directory")
    q=s.add_parser("studio");q.add_argument("project",nargs="?")
    return p

def main(argv=None):
    a=parser().parse_args(argv)
    try:
        if a.command=="doctor":
            data={k:bool(importlib.util.find_spec(k)) for k in ("numpy","scipy","control","matplotlib","PySide6","pyqtgraph")}
            data.update(version=version("aethercontrol"),ffmpeg=shutil.which("ffmpeg"),ffprobe=shutil.which("ffprobe"))
            data["platform"]=platform.platform();data["cpu"]=platform.processor() or platform.machine()
            data["dependency_versions"]={k:version(k) for k in ("numpy","scipy","control","matplotlib","PySide6","pyqtgraph") if data[k]}
            data["encoders"]=[]
            if data["ffmpeg"]:
                try:
                    enc=subprocess.run([data["ffmpeg"],"-hide_banner","-encoders"],capture_output=True,text=True,timeout=10,check=True).stdout
                    data["encoders"]=[k for k in ("libx264","mpeg4") if k in enc]
                except (OSError,subprocess.SubprocessError): pass
            print(json.dumps(data));return 0 if all(data[k] for k in ("numpy","scipy","control","matplotlib")) else 3
        if a.command=="examples":
            if a.action=="list": print("\n".join(names()))
            else:
                if not a.name or not a.out: raise ControlError("example name and --out required")
                if Path(a.out).exists(): raise ControlError("output exists")
                save_project(example(a.name),a.out)
            return 0
        if a.command=="studio":
            from .studio import launch
            return launch(a.project)
        if a.command=="export":
            export_saved(a.run,a.out,a.format.split(","),a.fps,(1920,1080) if a.resolution=="1080p" else (1280,720));return 0
        if a.command=="inspect-exchange":
            print(json.dumps(import_exchange(a.directory)["metadata"]));return 0
        p=load_project(a.project)
        if a.command=="exchange":
            export_timeseries(simulate(p),a.out,a.frame);return 0
        if a.command=="tune":
            c=json.loads(Path(a.config).read_text(encoding="utf-8"))
            result=tune_pid(p,a.pid,a.plant,**c)
            with Path(a.out).open("xb") as f: f.write(canonical(serial(result)))
            return 0 if result["complete"] and result["winner"] is not None else 4
        if a.command=="validate": compile_graph(p);print('{"valid":true}');return 0
        if a.command=="simulate":
            from .schema import RunConfig
            config=p.as_dict()["run"]
            if a.seed is not None: config["seed"]=a.seed
            result=simulate(compile_graph(p),RunConfig(**config))
            export_run(result,a.out,("npz","csv","json"))
            return 0 if result.complete else 4
        if a.command=="sweep":
            import re
            match=re.fullmatch(r"graph\.blocks\.([A-Za-z][A-Za-z0-9_-]*)\.params\.([A-Za-z_]+(?:\[\d+\])*)",a.parameter)
            if not match: raise ControlError("supported path: graph.blocks.ID.params.name[index]")
            results=sweep(p,*match.groups(),[float(x) for x in a.values.split(",")])
            out=Path(a.out);out.mkdir(parents=True,exist_ok=False)
            for i,(v,result) in enumerate(results): export_run(result,out/str(i),("npz","json"))
            (out/"trials.json").write_bytes(canonical([{"value":v,"complete":r.complete} for v,r in results]))
            return 0 if all(r.complete for _,r in results) else 4
        ms=[m for m in p.as_dict()["models"] if m["id"]==a.model]
        if len(ms)!=1: raise ControlError("unknown model")
        s=parse_model(ms[0])
        if a.command=="analyze":
            if a.kind=="bode":
                max_w=min(1e3,np.pi/s.sample_s) if s.sample_s else 1e3
                result=frequency_response(s,np.geomspace(max_w/1e6,max_w,400))
            elif a.kind=="margins":
                max_w=min(1e3,np.pi/s.sample_s) if s.sample_s else 1e3
                result=margins(s,np.geomspace(max_w/1e6,max_w,1000))
            elif a.kind=="zeros": result={"zeros":zeros(s)}
            else: result=stability(s) if a.kind=="poles" else ranks(s)
        else:
            c=json.loads(Path(a.config).read_text(encoding="utf-8"))
            result=vars(lqr(s,c["Q"],c["R"]) if a.method=="lqr" else place_poles(s,c["poles"]))
        with Path(a.out).open("xb") as f: f.write(canonical(serial(result)))
        return 0
    except ControlError as e:
        if getattr(a,"json",False): print(json.dumps({"valid":False,"diagnostics":[asdict(e.diagnostic)]}))
        else: print(str(e),file=sys.stderr)
        code=e.diagnostic.code
        return 3 if code in ("UNSUPPORTED_MODEL","DEPENDENCY_UNAVAILABLE") else 4 if code in ("NUMERICAL_FAILURE","INFEASIBLE") else 5 if code=="RESOURCE_LIMIT" else 130 if code=="CANCELLED" else 2
    except (OSError,ValueError,TypeError,KeyError,ImportError) as e:
        print(str(e),file=sys.stderr);return 3 if isinstance(e,ImportError) else 5 if isinstance(e,OSError) else 2
    except KeyboardInterrupt: return 130
