import os
import shutil
import subprocess
import xml.etree.ElementTree as ET
import numpy as np
import pytest
from aethercontrol import Project,simulate
from aethercontrol.experiments import example
from aethercontrol.export import export_run,load_run

@pytest.mark.media
def test_media(tmp_path):
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        if os.environ.get("AETHER_MEDIA_REQUIRED")=="1": pytest.fail("FFmpeg/ffprobe required")
        pytest.skip("scoped core lane has no encoder")
    p=example("unicycle_path");d=p.as_dict();d["run"]["duration_s"]=2.
    r=simulate(Project.from_dict(d));out=tmp_path/"film"
    m=export_run(r,out,("npz","csv","svg","png","mp4"))
    assert m["video"]["frames"]==60
    assert ET.parse(out/"signals.svg").getroot().tag.endswith("svg")
    from PIL import Image
    im=np.asarray(Image.open(out/"signals.png"))
    assert im.shape[:2]==(720,1280) and np.std(im)>1
    # Compare independently decoded first and last frames.
    cmd=[shutil.which("ffmpeg"),"-v","error","-i",str(out/"signals.mp4"),"-vf","select=eq(n\\,0)+eq(n\\,59)","-fps_mode","passthrough","-f","rawvideo","-pix_fmt","rgb24","-"]
    raw=subprocess.check_output(cmd)
    size=1280*720*3
    assert len(raw)==2*size and raw[:size]!=raw[size:]
    t,a,_=load_run(out);np.testing.assert_equal(t,r.time_s);np.testing.assert_equal(a["p.out"],r.arrays["p.out"])
