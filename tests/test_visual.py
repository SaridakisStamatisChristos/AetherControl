import numpy as np
from aethercontrol.visual import pendulum_geometry,descriptor,scene_data
from aethercontrol.experiments import example
from aethercontrol import simulate

def test_pendulum_geometry():
    np.testing.assert_allclose(pendulum_geometry(np.pi/2,1),[1,0],atol=1e-12)

def test_recorded_pose():
    p=example("unicycle_path");r=simulate(p);d=scene_data(r.time_s,r.arrays,descriptor(p),r.time_s[100])
    np.testing.assert_array_equal(d["state"],r.arrays["p.out"][100])

def test_rotor_moves():
    p=example("motor_speed_normalized");r=simulate(p);d=descriptor(p)
    assert scene_data(r.time_s,r.arrays,d,0)["angle"]==0
    assert scene_data(r.time_s,r.arrays,d,r.time_s[-1])["angle"]>0
