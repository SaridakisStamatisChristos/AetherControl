"""Installed-wheel smoke from a directory outside the source checkout."""
import os
import socket
import tempfile
from pathlib import Path
from unittest.mock import patch
from aethercontrol import simulate
from aethercontrol.experiments import names,example
from aethercontrol.export import export_run

def blocked(*args,**kwargs): raise AssertionError("runtime network access attempted")
def main():
    with tempfile.TemporaryDirectory(prefix="Aether project é ") as tmp:
        previous = Path.cwd()
        try:
            os.chdir(tmp)
            with patch.object(socket.socket,"connect",blocked),patch.object(socket,"create_connection",blocked):
                for name in names():
                    r=simulate(example(name))
                    assert r.complete,(name,r.diagnostics)
                r=simulate(example("first_order_loop"))
                export_run(r,Path(tmp)/"run",("npz","csv","svg","png"))
                assert (Path(tmp)/"run/signals.png").stat().st_size>1000
        finally:
            os.chdir(previous)
    print("Installed-wheel offline socket-guard smoke passed")

if __name__=="__main__": main()
