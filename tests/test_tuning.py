from aethercontrol.experiments import example
from aethercontrol.tuning import tune_pid

def test_tuning():
    rows=tune_pid(example("pid_saturation"),"c","p",[.5,2],[.5,2],weights=(1,.01,1))
    assert rows["complete"] and len(rows["trials"])==4
    best=rows["winner"];assert best is not None
    m=best["metrics"]
    assert abs(best["score"]-(m["IAE"]+.01*m["effort"]+best["saturation_fraction"]))<1e-12
    assert best["score"]==min(x["score"] for x in rows["trials"] if x["score"] is not None)
