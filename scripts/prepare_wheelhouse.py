"""Build a platform-specific wheelhouse and record real file hashes."""
import argparse
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path

def sha(path):
    with path.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",required=True);a=p.parse_args()
    root=Path(__file__).resolve().parents[1];out=Path(a.out).resolve()
    out.mkdir(parents=True,exist_ok=False)
    tag=f"{sys.platform}-py{sys.version_info.major}{sys.version_info.minor}"
    constraints=root/"requirements"/(tag+".txt")
    command=[sys.executable,"-m","pip","wheel","--disable-pip-version-check","--only-binary=:all:","--wheel-dir",str(out)]
    if constraints.exists(): command+=["--constraint",str(constraints)]
    command+=[str(root)+"[studio,dev]"]
    subprocess.run(command,check=True)
    wheels=sorted(out.glob("*.whl"));pins={}
    for wheel in wheels:
        name,version,*_=wheel.name.split("-")
        name=name.replace("_","-").lower()
        if name in pins: raise RuntimeError("multiple wheels for "+name)
        pins[name]=version
    if "aethercontrol" not in pins: raise RuntimeError("project wheel missing")
    (out/"requirements.txt").write_text("".join(f"{n}=={v}\n" for n,v in sorted(pins.items()) if n!="aethercontrol"),encoding="utf-8")
    members={w.name:sha(w) for w in wheels};members["requirements.txt"]=sha(out/"requirements.txt")
    manifest={"schema":"aether.control.wheelhouse/1","python":[sys.version_info.major,sys.version_info.minor],"platform":sys.platform,"machine":platform.machine(),"members":members,"project_version":pins["aethercontrol"]}
    (out/"wheelhouse.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    print("LOCK_START "+tag);print((out/"requirements.txt").read_text(),end="");print("LOCK_END")
    print(json.dumps(manifest))

if __name__=="__main__": main()
