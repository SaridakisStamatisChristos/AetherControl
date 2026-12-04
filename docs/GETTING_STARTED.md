# Getting started with AetherControl

AetherControl is an offline scientific simulation candidate, not an actuator or real-time runtime. All time-domain runs use integer ticks, outputs before state updates, and zero-order-held inputs for linear continuous plants. Nonlinear plants use the explicitly selected numerical integrator and tolerances.

## First feedback experiment

1. Install using the README, then launch the studio with `aethercontrol studio`.
2. Select `first_order_loop` and Load example. The diagram shows reference r, signed sum e, proportional controller c and plant p.
3. Run. At Ts=0.01 s the independent recurrence is x[k+1]=(3 exp(-Ts)-2)x[k]+2(1-exp(-Ts)); its equilibrium is 2/3.
4. Select c, modify the gain, apply the inspector, and run again. Compare only matching sample grids and units; old results are not a current scientific measurement.
5. Export the recorded result using the studio or CLI. The export directory contains the project revision, manifest, metrics, diagnostics and recorded arrays.

## Python SDK

```python
import numpy as np
from aethercontrol import StateSpace, analyze, simulate, export_run
from aethercontrol.experiments import example

model = StateSpace([[-1]], [[1]], [[1]], [[0]])
response = analyze(model, {"kind": "step", "time_s": np.arange(101)*.01})
run = simulate(example("first_order_loop"))
assert run.complete
export_run(run, "first-run", ("npz", "csv", "svg", "png"))
```

Other analysis requests include impulse, initial, forced, frequency, bode, poles, ranks, zeros and margins. Continuous impulse feedthrough is returned separately, never replaced with an artificial finite spike. Frequency is rad/s; poles refer to the full internal state, not canceled transfer poles. Margins cover only the requested sampled grid.

## Physical playback and video

Load unicycle_path, spring_position, motor_speed_normalized, tank_normalized or pendulum_swing_down. The physical scene is drawn from recorded state arrays, with linear interpolation for rendering only. Export MP4 at 24 or 30 fps using installed FFmpeg. For a two-second clip at 30 fps, timestamps are 0 through 59/30 s; the simulation endpoint is excluded from video but retained in numeric outputs.

## Limits

Single-rate causal graphs only, explicit SI units, no arbitrary callbacks, no algebraic loops, no hardware control. Kalman graph channels are normalized dimensionless channels with D=0; SDK covariance calculations are available for linear discrete systems. G–L advanced campaigns are not part of this candidate. See the [checkpoint](evidence/checkpoint.md) for precise qualification gaps.
