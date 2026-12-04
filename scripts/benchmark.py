"""Reference-machine qualification harness; no timing claim until executed."""
import argparse
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path
import numpy as np
from aethercontrol import Project, StateSpace, simulate, compile_graph
from aethercontrol.analysis import forced_response, frequency_response
from aethercontrol.experiments import example
from aethercontrol.tuning import tune_pid
from aethercontrol.export import export_run

def clocked(p,n):
    d=p.as_dict();d["run"]["duration_s"]=n*d["run"]["sample_s"]
    return Project.from_dict(d)

def timed(fn,warmups=3,repetitions=10):
    for _ in range(warmups): fn()
    samples=[]
    for _ in range(repetitions):
        start=time.perf_counter();fn();samples.append(time.perf_counter()-start)
    return {"samples_s":samples,"p50_s":statistics.median(samples),"p95_s":float(np.quantile(samples,.95)),"min_s":min(samples),"max_s":max(samples),"warmups":warmups}

def sparse():
    blocks=[{"id":"s","kind":"constant","params":{"value":1,"unit":"1"}}]
    edges=[]
    for k in range(99):
        blocks.append({"id":f"g{k}","kind":"gain","params":{"gain":[[1]],"input_unit":"1","output_unit":"1"}})
        edges.append({"from":"s.out" if k==0 else f"g{k-1}.out","to":f"g{k}.in"})
    return Project.from_dict({"schema":"aether.control.project/1","id":"sparse","title":"100-block benchmark","models":[],"graph":{"blocks":blocks,"edges":edges,"probes":[f"g{k}.out" for k in range(99)]},"run":{"sample_s":.01,"duration_s":100}})

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--out",required=True);parser.add_argument("--workload",choices=["scalar","dense","sparse","bode","pid","video","startup"],required=True);parser.add_argument("--reference-description",required=True)
    a=parser.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=False)
    setup=time.perf_counter();rng=np.random.default_rng(42)
    if a.workload=="scalar":
        d=clocked(example("first_order_loop"),100_000).as_dict()
        d["graph"]["blocks"].append({"id":"monitor","kind":"gain","params":{"gain":[[1]],"input_unit":"1","output_unit":"1"}})
        d["graph"]["edges"].append({"from":"p.out","to":"monitor.in"});d["graph"]["probes"].append("monitor.out")
        plan=compile_graph(Project.from_dict(d));fn=lambda:simulate(plan)
    elif a.workload=="dense":
        A=rng.normal(0,.01,(12,12))-np.eye(12);B=rng.normal(0,.1,(12,4));C=rng.normal(0,.1,(4,12))
        s=StateSpace(A,B,C,np.zeros((4,4)));t=np.arange(10001)*.01;u=np.ones((len(t),4));fn=lambda:forced_response(s,t,u)
    elif a.workload=="sparse":
        plan=compile_graph(sparse());fn=lambda:simulate(plan)
    elif a.workload=="bode":
        s=StateSpace(rng.normal(0,.01,(16,16))-np.eye(16),np.ones((16,1)),np.ones((1,16)),[[0]]);w=np.geomspace(.01,1000,2000);fn=lambda:frequency_response(s,w)
    elif a.workload=="pid":
        p=clocked(example("pid_saturation"),1000);fn=lambda:tune_pid(p,"c","p",np.linspace(.1,2,10),np.linspace(.1,2,10))
    elif a.workload=="video":
        run=simulate(clocked(example("unicycle_path"),1000));counter=iter(range(10))
        fn=lambda:export_run(run,out/f"video-{next(counter)}",("mp4",),30,(1920,1080))
    else:
        fn=lambda:subprocess.run([sys.executable,"-m","aethercontrol","--help"],stdout=subprocess.DEVNULL,check=True)
    setup_s=time.perf_counter()-setup
    result=timed(fn,0,3) if a.workload=="video" else timed(fn)
    try:
        import resource
        rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:
        rss=None
    try: head=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    except (OSError,subprocess.CalledProcessError): head=None
    data={"workload":a.workload,"reference_description":a.reference_description,"commit":head,"python":sys.version,"platform":platform.platform(),"cpu":platform.processor() or platform.machine(),"blas":np.show_config(mode="dicts"),"threads":{k:os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")},"seed":42,"dtype":"float64","setup_s":setup_s,"rss_peak_process":rss,"rss_unit":"KiB on Linux; bytes on macOS","rss_method":"resource.ru_maxrss, whole process, not incremental","qualification":"Observed host only; no reference target asserted",**result}
    (out/"benchmark.json").write_text(json.dumps(data,indent=2),encoding="utf-8")
    print(json.dumps(data))

if __name__=="__main__": main()
