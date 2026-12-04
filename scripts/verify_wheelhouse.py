"""No-network wheelhouse integrity check, stdlib only."""
import hashlib
import json
import platform
import sys
from pathlib import Path

def main():
    root=Path(sys.argv[1]).resolve();p=root/"wheelhouse.json"
    if p.is_symlink() or p.stat().st_size>1_000_000: raise ValueError("invalid wheelhouse manifest")
    m=json.loads(p.read_text(encoding="utf-8"))
    if m.get("schema")!="aether.control.wheelhouse/1" or m["python"]!=list(sys.version_info[:2]) or m["platform"]!=sys.platform or m["machine"]!=platform.machine():
        raise ValueError("wheelhouse target mismatch")
    if set(m["members"])!={x.name for x in root.iterdir() if x.name!="wheelhouse.json"}: raise ValueError("wheelhouse member set mismatch")
    for name,digest in m["members"].items():
        if Path(name).name!=name or (name!="requirements.txt" and not name.endswith(".whl")): raise ValueError("unsafe member")
        q=root/name
        if q.is_symlink() or not q.is_file(): raise ValueError("unsafe wheel")
        with q.open("rb") as f:
            if hashlib.file_digest(f,"sha256").hexdigest()!=digest: raise ValueError("wheel checksum failure: "+name)
    print("Wheelhouse integrity and target verified")

if __name__=="__main__": main()
