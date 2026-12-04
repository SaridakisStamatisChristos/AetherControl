"""Install the actual candidate wheel without optional GUI or internet access."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
import venv

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--wheelhouse",required=True)
    a=parser.parse_args()
    wheelhouse=Path(a.wheelhouse).resolve()
    with tempfile.TemporaryDirectory(prefix="Aether core only ") as tmp:
        root=Path(tmp);env=root/"env";work=root/"project";work.mkdir()
        venv.EnvBuilder(with_pip=True).create(env)
        python=env/("Scripts/python.exe" if os.name=="nt" else "bin/python")
        subprocess.run([str(python),"-m","pip","install","--disable-pip-version-check","--no-index","--find-links",str(wheelhouse),"--constraint",str(wheelhouse/"requirements.txt"),"aethercontrol==1.0.0rc1"],check=True,cwd=work)
        def run(*args,code=0):
            p=subprocess.run([str(python),"-m","aethercontrol",*args],cwd=work,capture_output=True,text=True,encoding="utf-8",env={**os.environ,"PYTHONUTF8":"1"})
            assert p.returncode==code,(args,p.returncode,p.stdout,p.stderr)
            return p.stdout
        info=json.loads(run("doctor","--json"))
        assert info["numpy"] and info["scipy"] and not info["PySide6"] and not info["pyqtgraph"],info
        run("--help")
        run("examples","copy","first_order_loop","--out","project.json")
        run("simulate","project.json","--out","run")
        run("studio",code=3)
        subprocess.run([str(python),"-c","import sys,aethercontrol; assert not any(k.startswith(('PySide6','pyqtgraph')) for k in sys.modules)"],cwd=work,check=True)
        assert (work/"run/arrays.npz").stat().st_size>100
        print("CORE_ONLY_OFFLINE_PASS",json.dumps(info))
if __name__=="__main__": main()
