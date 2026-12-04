"""Collect exact installed distribution metadata and bundled license files."""
import argparse
import hashlib
import json
import shutil
from importlib.metadata import distributions
from pathlib import Path

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",required=True);a=p.parse_args()
    out=Path(a.out);out.mkdir(parents=True,exist_ok=False);rows=[]
    for d in sorted(distributions(),key=lambda d:d.metadata["Name"].lower()):
        name=d.metadata["Name"];row={"name":name,"version":d.version,"license_expression":d.metadata.get("License-Expression"),"license":d.metadata.get("License"),"classifiers":d.metadata.get_all("Classifier",[]),"files":[]}
        for i,file in enumerate(d.files or []):
            parts=[x.lower() for x in file.parts]
            if not any(x.startswith(("license","licence","copying","notice")) for x in parts): continue
            src=Path(d.locate_file(file))
            if not src.is_file() or src.stat().st_size>16_000_000: continue
            dest=out/"texts"/name/f"{i}-{src.name}";dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest)
            with dest.open("rb") as stream: sha=hashlib.file_digest(stream,"sha256").hexdigest()
            row["files"].append({"original":str(file),"inventory":str(dest.relative_to(out)),"sha256":sha})
        rows.append(row)
    (out/"licenses.json").write_text(json.dumps(rows,indent=2),encoding="utf-8")

if __name__=="__main__": main()
