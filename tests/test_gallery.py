from aethercontrol.experiments import names,example
from aethercontrol import simulate
import numpy as np
import pytest

@pytest.mark.parametrize("name",names())
def test_gallery(name):
    result=simulate(example(name))
    assert result.complete, result.diagnostics
    assert len(result.time_s)==501
    for a in result.arrays.values(): assert np.isfinite(a).all()

def test_unicycle_oracle():
    r=simulate(example("unicycle_path"));t=r.time_s
    np.testing.assert_allclose(r.arrays["p.out"][:,0],2*np.sin(.5*t),rtol=1e-6,atol=1e-8)
    np.testing.assert_allclose(r.arrays["p.out"][:,1],2*(1-np.cos(.5*t)),rtol=1e-6,atol=1e-8)
