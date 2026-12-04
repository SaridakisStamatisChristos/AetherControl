# Experiment catalogue

All examples are editable project JSON and execute through the public simulator. No prerecorded output is used. Default sample period 0.01 s, duration 5 s; exact settings and units are in each project. Continuous LTI plants use exact held-input propagation; nonlinear examples use held-input RK45 with stated tolerances. The finite run is not an asymptotic stability certificate.

| Example | Input/edit | Independent expectation or invariant |
|---|---|---|
| first_order_loop | step amplitude / gain | sampled recurrence with equilibrium 2/3 |
| first_order_fast | step / gain | continuous plant pole -2, closed-loop DC gain 1/2 for K=2 |
| second_order_damping | step / damping coefficient | conjugate poles, oscillatory transient for underdamped plant |
| rlc_equivalent | numerator / reference | normalized 1/(s²+0.5s+1); no physical component values inferred |
| sampled_delay | step value | one tick latency, initial stored zero |
| pid_saturation | gain / limits | internal actuator within bounds; back-calculation uses actual minus raw command |
| spring_position | force gain / stiffness | xdot=v, m vdot=F-bv-kx; m, m/s and N |
| motor_speed_normalized | reference voltage/speed gain | current and angular speed satisfy electrical/mechanical balance, no load torque in demo |
| thermal_normalized | step / pole | first-order normalized deviation, not thermodynamic model |
| tank_normalized | reference / time constant | signed level deviation, not absolute tank volume |
| pendulum_swing_down | initial theta / torque | angle from hanging, small-angle period 2π√(l/g); damping dissipates energy |
| lqr_double_integrator | initial state / gain | sampled regulation with Ad−BdK, not continuous closed-loop poles |
| observer_estimate | gain / initial estimate | error e[k+1]=(A−LC)e[k] |
| noisy_kalman | Q/R/seed | process and sensor independent streams; Joseph covariance; missing ticks 40–42 skip correction; NIS and innovation zero placeholders only when measurement_valid=0 |
| unicycle_path | v / omega | x=v sin(ωt)/ω, y=v(1−cos(ωt))/ω, unwrapped theta=ωt; straight-line limit |

Comparisons require equal time arrays and channel units. Exported raw arrays are never decimated. The uncertainty display uses estimate ± sqrt(P diagonal), one standard deviation, not a confidence guarantee.
