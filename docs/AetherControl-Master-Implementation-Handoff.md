# AetherControl — Master Implementation Handoff

**Version:** 1.0 | **Date:** 2026-12-03 | **Development wave:** II, project 3/7  
**Target:** https://github.com/SaridakisStamatisChristos/AetherControl  
**Status:** implementation specification, not implemented or empirically qualified.  
**Authority:** prepare implementation in a separate session; this document does not authorize deployment, device actuation, publication or merge.  
**Delivery:** A1–F5 initial release; G1–L5 advanced releases; 60 separately gated subcampaigns.

## 1. Mission, product and boundaries

AetherControl is a local scientific control-engineering laboratory. It lets students, researchers and engineers build models, interconnect feedback loops, simulate and inspect their dynamics, design controllers, and communicate the resulting science using editable diagrams, plots and animations. It occupies the space between script-only numerical libraries and costly graphical engineering environments. It is not a clone of Simulink, an industrial PLC runtime, a flight-control system or a certified digital twin. A simulation result must never imply that the controller is safe on real hardware. No hardware connection, serial port, robot actuation or automatic external command is included in A–L. Robotics experiments are mathematical and visual simulations.

The initial product must support a complete journey: create an open-loop plant from a transfer function or state-space matrices, inspect poles and frequency response, add a controller in a visual feedback diagram, simulate against a reference and disturbance, adjust a gain, compare traces and export the project and its scientific evidence. It must also permit entering matrices and running a multivariable state feedback experiment with no diagram. Every built-in experiment must use the same public numerical interface as the SDK and CLI. Screenshots, hard-coded demonstrations and disconnected mock graph nodes are not implementations.

Target users include undergraduate control students studying transient response and stability, engineers exploring PID saturation and sample time, mathematics users investigating eigenvalues and controllability, and researchers prototyping estimators and optimization-driven control. AetherControl should be approachable without hiding the mathematical assumptions: an experiment always exposes its time domain, units, sampling rule, solver and tolerance, initial conditions, controller equations, and validation status. The studio presents both mechanism and consequence, with synchronized block signals, trajectories and actuator effort.

### 1.1 Release shape

A–F constitute the bounded, ambitious two-day sprint. Deliver a Python desktop application with linear continuous and discrete systems, single-rate causal block networks, interactive PID, basic linear observer and Kalman filtering, LQR, actual scientific figures and recorded animation. Support a small explicit nonlinear plant library (pendulum and simple kinematic robot) using sample-and-hold simulation, not arbitrary nonlinear diagram solving. MPC belongs to G–L; the first release must not show a dead MPC menu. Advanced estimation, constrained optimization, nonlinear analysis, identification, multirate scheduling, robust methods and acceleration have their own acceptance gates. A two-day sprint is a target, not a guarantee of implementation effort. If time is insufficient, report exact open subcampaigns rather than silently dropping functionality.

AetherControl does not solve general differential-algebraic systems, arbitrary hybrid models, symbolic model compilation, unbounded expressions, general real-time scheduling or general nonlinear optimization in v1.0. No user-authored Python evaluation in a project file. No license-dependent MATLAB/Simulink import, mandatory browser server, account, analytics service, GPU, Blender or paid API. Advanced extensions must preserve the initial project format and be optional where dependencies are heavy. CPU-only rendering is mandatory. An explicit error is preferable to a physically meaningless plot.

### 1.2 Hard requirements and decision ledger

| ID | Contract | Evidence owner / closing proof |
|---|---|---|
| R01 | Offline CPU operation on Windows and Ubuntu | A1,F4: isolated installed-wheel workflow, no network |
| R02 | Units, domain, dimensions, finite inputs, causal graph semantics | A2,A3,C1,C2: negative tests and independent calculations |
| R03 | Reproducible linear and nonlinear simulations | A4,B1,B2,C3,D4: analytic or independent oracle and replay |
| R04 | Time/frequency analysis and stability without false certification | B3–B5: analytic fixtures, ill-conditioned cases |
| R05 | Real PID, actuator constraints, state feedback and estimation | C4,C5,D1–D3: explicit recurrence and benchmark fixtures |
| R06 | Usable graphical studio with editable projects and scientific animation | E1–E5: headless integration plus actual desktop smoke |
| R07 | CLI, Python SDK and honest SVG/PNG/MP4/data exports | F1,F2: artifact decode, values and exact revision linkage |
| R08 | Integration contracts with sibling engines without runtime coupling | F3,K1–K5: offline exchange fixtures and provenance |
| R09 | Independent verification, regressions, performance methodology, CI | A5,F5,L5: evidence ledger and reproducible commands |
| R10 | All 30 advanced gates specified and separately executable | G–L: each feature's tests and integration regression |
| R11 | No placeholders, hidden numerical approximations or fabricated claims | all: requirement trace, explicit diagnostic, evidence audit |
| R12 | Safe local file handling and no hardware actuation | A2,F4,L5: malformed file/path tests and capability review |

Each requirement starts OPEN; individual subcampaigns map to these parent IDs below. At implementation, use machine-readable records with requirement ID, owner, hard/optional flag, applicability, commit, test command, artifact hash, environment, state (`VERIFIED`, `PARTIAL`, `UNVERIFIED`, `FAILED`, `N/A`) and rationale. N/A requires documented applicability; it cannot erase requested functionality. Record numerical targets separately from actual observations. In particular Windows GUI tests and performance targets are not verified by Linux unit tests. Do not equate role-separated review with independent execution.

Assumptions selected for the handoff: Python 3.11/3.12 x86-64 initial support; PySide6 desktop; SI-oriented values and explicit units; float64/complex128 CPU kernels; synchronous one-clock diagrams; ZOH sampled-data feedback around continuous plants; JSON projects and NPZ arrays; optional OSQP in later campaigns. Each is reversible with a documented ADR and rerun of affected gates. The repo's current head and existing code are not asserted by this planning document. Inspect them before changing anything. Adopt compatible existing functionality instead of rewriting it. No change to other Aether repositories is implied.

## 2. Open-source landscape and reuse decisions

Use a thin Aether-specific semantic layer around mature numerical software. Do not reimplement matrix exponentials, CARE/DARE, general eigensolvers, FFT, sparse factorization or QP optimization merely for branding. Reuse an upstream API, not an entire application architecture. License statements below describe upstream projects generally; verify the exact locked distribution, optional native libraries, wheel metadata, assets and transitive licenses before packaging. Preserve SPDX notices and upstream attribution. Do not assign a repository license without owner authority.

| Project / reference | Capabilities | Decision and constraints |
|---|---|---|
| [python-control](https://python-control.readthedocs.io/en/stable/) / [repository](https://github.com/python-control/python-control) | LTI models, interconnection, time and frequency analysis, controller design | Required analysis dependency; BSD-style upstream. Wrap explicit shapes, timebase and sign. Do not use optional Slycot as a mandatory dependency. Select SciPy solver methods where offered and test absent-Slycot environment. |
| [SciPy](https://docs.scipy.org/doc/scipy/reference/) | `signal.cont2discrete`, `linalg.expm`, Riccati equations, `integrate.solve_ivp`, `signal.place_poles`, least squares | Required, BSD-3-Clause upstream. Matrix exponential and solver implementations are authoritative backends; independently verify with closed-form cases rather than another call to the same algorithm. |
| [NumPy](https://numpy.org/doc/stable/) | Dense numerical arrays, linear algebra, RNG and portable data | Required, BSD-3-Clause upstream. Pin exact version and record linked BLAS, threads and architecture. |
| [FilterPy](https://github.com/rlabbe/filterpy) | Bayesian filtering reference and implementations | MIT upstream; optional reference adapter for G, not required for simple transparent Joseph-form Kalman implementation. Verify covariance conventions, version and maintenance before adoption. |
| [OSQP](https://osqp.org/docs/) | Sparse convex quadratic optimization and documented MPC example | Apache-2.0 upstream; optional G–L solver extra for constrained linear MPC. Check residuals in original units and status; never trust a returned vector blindly. |
| [CVXPY](https://www.cvxpy.org/) | Convex modeling, solver selection | Apache-2.0 upstream; optional independent modeling/reference environment for H; using OSQP underneath does not give solver independence. No mandatory solver requiring license fees. |
| [CasADi](https://web.casadi.org/) | Automatic differentiation and nonlinear optimization | LGPL upstream; candidate only for advanced nonlinear MPC with explicitly supported solver builds. Do not bundle third-party binaries without checking their own terms. |
| [SymPy](https://www.sympy.org/) | Symbolic equations and Jacobians | BSD upstream; advanced opt-in symbolic derivation from trusted templates; no unsafe string parsing of imported content. |
| [OpenModelica](https://openmodelica.org/) and [FMI](https://fmi-standard.org/) | Equation-oriented modeling and exchange | Compare capability; defer native execution/import of arbitrary FMUs. FMI is a standard, not a promise of universal interoperability. No automatic download or execution of embedded code. |
| [GNU Octave control](https://gnu-octave.github.io/pkg-control/) | Established analysis/control tools | Optional external numerical comparison, GPL ecosystem; do not copy source into a differently licensed repository. Keep comparator separate and record methods and versions. |
| [Scilab/Xcos](https://www.scilab.org/software/xcos) | Graphical dynamic system modeling | Product reference; not a runtime dependency. AetherControl differentiates through compact offline experiments and a common scientific evidence interchange, not feature-parity claims. |
| [PySide6](https://doc.qt.io/qtforpython-6/), [PyQtGraph](https://www.pyqtgraph.org/), [Matplotlib](https://matplotlib.org/) | Native widgets, interactive plots and publication figures | Qt LGPL/GPL/commercial options, PyQtGraph MIT, Matplotlib PSF-style upstream. Use Qt community-compatible modules, preserve replaceability and notices as applicable. Avoid importing PyQt/PySide simultaneously. |
| [FFmpeg](https://ffmpeg.org/legal.html) | Video encoding and inspection | External installed executable with build-specific licensing; LGPL/GPL configuration varies. Detect encoder support, never assume H.264 is present. Document installation and build provenance. |

Primary references for the chosen APIs: [python-control forced_response](https://python-control.readthedocs.io/en/stable/generated/control.forced_response.html), [python-control response guide](https://python-control.readthedocs.io/en/latest/response.html), [SciPy cont2discrete](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.cont2discrete.html), [OSQP MPC formulation](https://osqp.org/docs/examples/mpc.html), [FilterPy documentation](https://filterpy.readthedocs.io/en/latest/), [Qt licensing](https://doc.qt.io/qtforpython-6/commercial/index.html). These were consulted for API/reuse selection; they do not prove compatibility of future locked wheels. Scientific foundation references: Åström and Murray, *Feedback Systems*, [open companion](https://fbsbook.org/); Boyd and Vandenberghe, *Convex Optimization*, [author site](https://web.stanford.edu/~boyd/cvxbook/); standard discrete state-space and Gaussian estimation identities in Section 4. No claim of novel control mathematics is made.

Rejected architecture: a new C++ simulator would introduce binary packaging and scientific maintenance overhead before profiling. A browser/localhost server adds process and ports without necessary collaboration. Arbitrary block callbacks create an unsafe import surface and ambiguous semantics. Reusing an entire Xcos/OpenModelica frontend would couple formats, lifecycle and licenses to an unrelated product. Adopt existing algorithms through explicit interfaces; keep those decisions revisitable after measured bottlenecks.

## 3. Architecture, ownership and topology

The package is a single local application, with a Qt main process and one bounded worker for simulations/exports. Numerical functions can execute headlessly without importing Qt. No database or daemon is needed. A project is an immutable logical snapshot when executed; mutable editor state is owned by the UI. The compiler builds an execution plan from a validated project. That plan binds only declared block types and model types. Run results are immutable arrays, diagnostics and provenance. Plotting and animation consume the same stored result rather than resimulating through different equations.

```mermaid
flowchart LR
    P[Project JSON / SDK] --> V[Schema and domain validation]
    V --> C[Graph compiler and model adapters]
    C --> S[Deterministic simulation / analysis]
    S --> R[Run result and evidence]
    R --> U[Qt studio and plots]
    R --> X[Data, SVG, PNG, MP4]
    R --> I[Aether exchange bundle]
    U --> P
    U --> Q[Bounded job controller]
    Q --> C
```

Dependency direction is `schema → models → numerics → simulation/analysis → experiment → application adapters`; arrows denote data movement above, not Python imports. GUI and CLI depend inward; kernel never depends on GUI, exporter or sibling repo. Models define state labels and shape; the numerics layer implements algorithms with explicit tolerances; simulation owns clock and causal schedule; analysis owns transfer/eigen/frequency and design adapters. Do not duplicate PID or model simulation equations in the GUI. No global mutable RNG or shared mutable library state. Nonlinear functions are pure in x,u,t,parameters; no I/O. Model registry is static in A–F. No executable project extension.

```
AetherControl/
  AGENTS.md                  # authoritative engineering contract
  CLAUDE.md                  # continuation and evidence discipline
  README.md                  # install, screenshots, examples, limits
  pyproject.toml             # build, extras, console entry
  requirements/              # pinned platform-compatible dependency locks
  THIRD_PARTY_NOTICES.md     # licenses and provenance; owner-approved LICENSE
  install.ps1                # Windows bootstrap and offline option
  install.sh                 # Ubuntu bootstrap and offline option
  aether.ps1 / aether.sh     # natural launcher wrappers
  schemas/                   # JSON Schema, exchange, result metadata
  src/aethercontrol/
    __init__.py              # stable public names, no Qt import
    errors.py                # structured diagnostic taxonomy
    schema.py                # parse, validate, migrate, canonicalize
    units.py                 # dimensions and explicit conversions
    models/                  # lti, pendulum, motor, robot and registry
    numerics/                # linear adapters, discretization, linear solves
    analysis/                # time, frequency, stability, design, metrics
    blocks/                  # ports, sources, gains, PID, delay, plant, sink
    graph/                   # validation, SCC, stable schedule, compile
    simulation/              # timebase, state, run loop, sampled plant
    estimation/              # observer, linear Kalman, diagnostics
    experiments/             # templates, sweeps, comparison
    io/                      # project store, result arrays, exchange
    viz/                     # plotting, scenes, layout, render styles
    export/                  # CSV NPZ JSON SVG PNG MP4
    app/                     # Qt windows, commands, inspector, worker
    cli.py                   # argparse/Typer command boundary
    sdk.py                   # documented public API
  examples/                  # editable JSON and expected claims
  tests/
    unit/                    # contract and numerical units
    oracle/                  # independent analytic, high-precision references
    property/                # randomized seeded invariants
    integration/             # graph, IO, CLI, export, UI
    fixtures/                # versioned inputs, golden scientific values
    adversarial/             # invalid inputs, timebase, numerical pathology
  benchmarks/                # workload definitions and runner, raw reports
  docs/                      # concepts, equations, tutorials, ADRs, evidence
  scripts/                   # doctor, audit, offline wheelhouse, smoke
  .github/workflows/         # scoped verification and final matrix
```

For advanced work add `identification`, `robust`, `mpc`, `hybrid`, `robotics`, `backends` and `integration` only when their campaign is active. Each new solver is a backend implementation under a public protocol, not a silent modification to the initial integrator. Each file and test must trace to a requirement or named support obligation. Keep logs and temporary render files outside source. Use `platformdirs` for settings or documented platform-native paths, but project and outputs are user-selected, portable folders.

### 3.1 Concurrency, lifecycle, errors

Simulation is single-thread deterministic at the logical scheduler level. BLAS thread count is fixed for repeatability tests; no guarantee of bitwise identity across hardware, BLAS implementations or library versions. Qt signals send only progress, diagnostics and immutable snapshots to GUI thread; all widget mutation happens in that thread. Bound plot refresh to 30 Hz; simulation time is never tied to paint timing. Use request IDs and project revision hashes so a late result cannot overwrite a newer experiment. Cancellation is cooperative at tick/chunk boundaries and between solver calls; a long library call may delay cancellation, and UI must remain responsive. Do not claim hard real-time. A queued replacement run cancels the previous request; only one heavy job is active by default. Cap worker queues, array allocation, animation duration and imported file sizes before allocation. Terminate encoder process on cancellation and clean temporary files.

Distinguish `VALIDATION_ERROR`, `UNSUPPORTED_MODEL`, `DOMAIN_MISMATCH`, `ALGEBRAIC_LOOP`, `UNIT_MISMATCH`, `NUMERICAL_FAILURE`, `ILL_CONDITIONED`, `RESOURCE_LIMIT`, `DEPENDENCY_UNAVAILABLE`, `CANCELLED`, `INFEASIBLE`, `UNVERIFIED_RESULT`. Errors carry stable code, path/field, readable reason, remedy and optional bounded numerical diagnostics. `ILL_CONDITIONED` can accompany valid numerical output only when explicitly flagged; failure must not masquerade as an empty successful result. CLI exit codes: 0 success, 2 invalid input, 3 unsupported/dependency, 4 numerical/infeasible, 5 IO/resource, 130 cancellation. Partial results carry `complete=false`, time interval and stop reason and must not enter default completed-run comparison. Never display extrapolated data as computed.

## 4. Scientific foundations and numerical contracts

### 4.1 Units, model domain and precision

Continuous state-space is xdot=A x+B u, y=C x+D u; discrete is x[k+1]=A x[k]+B u[k], y[k]=C x[k]+D u[k]. Let n states, m inputs, p outputs: A(n,n), B(n,m), C(p,n), D(p,m), x(n), u(m), y(p). Permit n=0 for static gain using exact empty-array shapes; m,p positive, no implicit broadcast or transpose. Time axis always seconds; frequency rad/s internally and Hz only as a display conversion. Discrete frequency z=exp(j omega Ts) with 0<=omega<=pi/Ts. Continuous frequency s=j omega. Discrete sample time Ts finite positive; continuous timebase explicit enum, never infer from missing dt or use library ambiguous `True` values. Declare each port shape and unit; gains linking heterogeneous dimensions have explicit input/output unit contracts. Convert known units (e.g. rpm to rad/s) on edit/import, store canonical SI and retain display preference. Angle rad is dimensionless physically but typed as angle for editor mistakes; no silent degrees. Units of A_ij are state_i/(state_j*s) in continuous models and state_i/state_j in discrete models, analogous B/C/D. Metadata tracks state/input/output names and scales; no numeric normalization without recorded transformation. Float64 and complex128; all input coefficients finite. Exact NaN/Inf JSON rejected. Nonfinite internal result stops run with diagnostics. Explicit zero-state gain uses D directly, no eigensolver.

Transfer function coefficient arrays are descending powers of s or z, not z^-1. Normalize leading denominator coefficient to one; trim exact leading zeros only, reject zero denominator. Proper means degree numerator <= denominator; improper transfer function can be analyzed symbolically/frequency-only in advanced work but cannot be realized in the initial causal simulator. Preserve pure gain and zero transfer correctly. Do not silently cancel pole-zero pairs or claim internal stability based on a reduced transfer function. `ss2tf` may be ill-conditioned; conversion roundtrips compare responses rather than basis/state identity, with high-order warnings. v1 SISO transfer functions, MIMO via state-space. For linear systems internally use explicitly validated python-control/SciPy adapters; convert returned time/output shapes at one boundary.

### 4.2 Time simulation and sampled-data semantics

For continuous LTI under constant held u over h, augmented exponential yields

```
exp(h [[A,B],[0,0]]) = [[Ad,Bd],[0,I]]
x_next = Ad @ x + Bd @ u
```

This works when A is singular; never compute A^-1(Ad-I)B as the general solution. Use SciPy `cont2discrete` or `expm`, cache by immutable model and h. Do not accidentally apply a discrete matrix for a continuous step or discretize twice. Explicit user-selected Tustin maps s=(2/Ts)(z-1)/(z+1), not the same input assumption as ZOH; expose method and sample time. For a discrete system at Ts, advance exactly once per logical tick. For continuous nonlinear model use `solve_ivp` with constant held input on each interval, rtol=1e-8, scale-aware atol default 1e-10 times declared state scale, verify success and exact final time. Permit RK45/DOP853; Radau/BDF can be selected for stiffness with solver metadata, not silent fallback. Event handling in v1 restricted to declared terminal bounds; no hidden discontinuous integration. Discontinuity in external input occurs exactly at tick boundaries and triggers fresh held interval. The output samples are computed at t[k]=k*Ts using x[k], u[k], then state advances. At final sample t[N] no extra state update. Build time from integer indices, require duration/Ts integral within declared float tolerance 1e-9 in tick units, or require explicit user adjustment. Do not round silently. Reject zero/negative step or excessive N before memory allocation. CLI and GUI agree exactly on sample count. Open-loop forced response may choose a declared interpolation mode, but the closed-loop graph uses ZOH semantics; distinguish continuous analytic step/impulse from discrete samples. Continuous direct feedthrough D contributes a Dirac impulse in impulse response; display its separate weight D, never a fabricated finite spike. Discrete unit-sample impulse amplitude 1 has a different convention than unit-area input; explicitly label.

At each graph tick, read all stored states, evaluate direct-feedthrough outputs in stable topological order, compute all next states using the resolved inputs, and commit atomically. Stateful output may depend on current input if D!=0 or proportional PID path exists; a stateful block does not necessarily break a loop. A unit delay emits previous stored input then updates. A plant with D=0 emits Cx even before input resolved. An integrator emits its stored x, not x_next. An algebraic strongly connected component of instantaneous dependencies is rejected in v1, even if a linear equation could solve it; diagnostics list cycle and possible insertion of a physically justified delay (never silently insert). When two input ports feed a Sum, port order and signs are explicit. Reference and disturbance generators are deterministic functions of integer tick and seed; RNG draws are indexed or precomputed per source with stable independent streams. Worker scheduling must not alter draws. Scope probes are read-only and never change scheduler outputs.

### 4.3 Analysis, stability and numerical conditioning

Frequency response G(s)=C(sI-A)^(-1)B+D, computed via solve, not explicit inverse. Reject/mark poles on the evaluation frequency rather than hide singularities. For discrete replace s with z; do not plot above Nyquist. Magnitude in dB is 20 log10|G| for amplitude; zero magnitude is -infinity internally represented with mask/status, not arbitrary floor in scientific export. Phase uses atan2 and optional unwrap with masked discontinuities. MIMO singular values are separate from scalar Bode traces; no single SISO gain or phase margin for MIMO. Feedback sign defaults negative with explicit loop definition L=PC, closed transfer L/(1+L) when proper and well posed. Track open-loop poles separately from closed-loop state eigenvalues. Nyquist and root locus plots are diagnostics, not proofs when contour/crossing coverage is incomplete. Return all sampled crossings or report incomplete search; use bracketed refinement and defined search range. No crossing gives unavailable or infinite only if justified by analytic conditions; avoid default 180°/infinite claims.

Continuous asymptotic stability requires all eigenvalues Re(lambda)<0; discrete requires spectral radius<1. Use scale-aware numerical boundary bands: for continuous, eps=1e-9 max(1,||A||_2) s^-1 (after declared coordinate scaling); for discrete, eps=1e-9 max(1,||A||_2). Return `stable`, `unstable`, `boundary_or_uncertain`; boundary cannot automatically mean Lyapunov stable, defective Jordan blocks may grow. Poor conditioning warns and can force uncertain even outside the band. Never derive stability only from simulation duration or hidden pole cancellation. Controllability matrix [B,AB,...,A^(n-1)B] and observability matrix stacked [C;CA;...;CA^(n-1)] use SVD rank with recorded threshold; provide singular values and condition diagnostics. High order/scale may require PBH test or staircase methods in advanced work. Rank deficiency does not by itself mean unstabilizable or undetectable. LQR/observer design prechecks relevant modes, not blanket full-rank requirement for algorithms that admit stable uncontrollable modes.

### 4.4 PID and control design

Define error e=r-y, proportional setpoint weight beta default 1, derivative on measurement by default. For sample period Ts, tau_f>0, derivative filter d[k]=a*d_prev+(1-a)*(y[k]-y_prev)/Ts, a=exp(-Ts/tau_f). u_raw=Kp*(beta*r-y)+I-Kd*d; u=clip(u_raw,umin,umax). Integral update I_next=I+Ts*(Ki*e+Kaw*(u-u_raw)) for back-calculation (Kaw units 1/s). Conditional integration instead freezes when saturation and Ki*e drives further into saturation; signed gains are allowed, test the actual integral increment sign. User selects off/back-calculation/clamping; no two mechanisms applied simultaneously. Initialize y_prev=y[0] and d=0 unless initial values explicit. Ki=0 with back-calculation may still evolve I by stated rule; UI must make this visible. If Kd=0 skip derivative computation safely. Clamp and slew limiter are distinct: any downstream saturation must either feed actual actuator value to a supported anti-windup architecture or be clearly not accounted for. v1 internal actuator clamp only for PID back-calculation. Discrete derivative algorithm is explicitly a filtered backward difference, not exact discretization of ideal derivative. Provide controller equation and state plots. Gains tuned via bounded parameter sweep or transparent model-based rules with documented assumptions; no universal automatic tuning guarantees. Score with tracking error, control effort, saturation fraction and instability flag. Compare under same plant, reference, initial conditions and constraints.

Continuous LQR solves A^T P+PA-PBR^-1B^T P+Q=0; K=R^-1B^T P, u=-Kx. Discrete uses DARE with K=(R+B^TPB)^-1B^TPA. Q symmetric PSD, R symmetric PD, shape appropriate. Use SciPy CARE/DARE, validate P symmetry, PSD, normalized residual and closed-loop eigenvalues. If solver fails or stabilizing solution uncertain, do not produce controller as valid. LQR is regulation; tracking requires explicit reference feedforward or integrator, with equilibrium equations and attainable references checked. Pole placement uses SciPy place_poles, verify actual poles against desired multiset with assignment and conditioning notes; repeated pole constraints from backend are errors, not ignored. A fixed state-feedback gain used in sampled simulation must state continuous design vs discrete design. Continuous designed K evaluated at samples yields different closed-loop dynamics than continuous u=-Kx; compute and display correct sampled closed-loop poles Ad-BdK.

### 4.5 Estimation and nonlinear plants

Discrete Kalman filter convention: given posterior (xhat[k-1],P[k-1]), predict xminus=A xhat+B u[k-1], Pminus=A P A^T+Q; innovation v=z[k]-C xminus-D u[k] using explicitly defined current measurement feedthrough, S=C Pminus C^T+R. Solve for K=Pminus C^T S^-1 without forming inverse; update xhat=xminus+Kv; Joseph covariance P=(I-KC)Pminus(I-KC)^T+KRK^T. Symmetrize only roundoff and reject materially non-PSD; no arbitrary jitter added silently. Q PSD, R PD; distinguish process covariance per tick from continuous spectral density. Initial measurement at k=0 updates initial prior without prediction. Missing measurement skips correction; partial-channel support advanced. Noise draws use distinct seeded streams; ground truth available only for simulated examples. Controller that consumes measurement must avoid an instantaneous D feedthrough loop; v1 estimator-feedback experiments use D=0 or explicit prior prediction control. Observer recurrence xhat_next=A xhat+B u+L(y-C xhat-D u); error dynamics A-LC in discrete case (continuous analogous derivative); do not conflate this predictor observer gain with Kalman correction gain. Estimation metrics RMSE, innovation and normalized innovation squared where assumptions hold; do not claim a statistical filter is correct merely from one trajectory.

Nonlinear models: pendulum theta_ddot=-(g/l)sin(theta)-b/(m*l^2) theta_dot+tau/(m*l^2), state angle measured from hanging equilibrium. Positive torque increases theta, upright pi. Validate m,l>0, g>=0, b>=0. Kinematic differential-drive/unicycle xdot=v cos(theta), ydot=v sin(theta), thetadot=omega; pose in right-handed x-y plane. v and omega are commanded mathematical inputs only, optional limits explicitly modeled. Keep angle unwrapped in state; wrap display/error to [-pi,pi) with documented branch. DC motor state [i,omega], L idot=V-Ri-Ke omega, J omegadot=Kt i-b omega-tau_load; positive L,J,R; damping nonnegative, SI torque/back-emf constants separately specified, energy identity only when consistent units/Ke=Kt. Mass spring damper m xddot+b xdot+k x=f, canonical state [x,v]. First-order thermal or tank examples use a stated linearized normalized model, not full thermodynamics. All plants include equations, initial state and valid parameter ranges.

### 4.6 Metrics and evidence tolerances

Step metrics on declared reference: rise time first crossings 10% and 90% of commanded change for monotone response or explicitly first-crossing convention; interpolate between adjacent samples. Overshoot signed relative to step direction; settling time first sample after which all recorded samples remain inside ±2% of step magnitude, marked `observed_window_only`, null if not established; not asymptotic guarantee. Zero command change makes rise/overshoot undefined. Steady error last-window mean only, include window duration and warn if drifting. IAE and ISE trapezoidal integration on actual time grid; actuator effort integral of u^2 in declared units; multidimensional per-channel metrics unless weights explicitly declared. Stability of closed nonlinear simulation is not inferred from finite metrics. Compare arrays with scaled norm or atol+rtol*abs(reference) and exact shape/time. Default analytic linear fixture tolerance 1e-9 relative +1e-11 absolute; nonlinear closed-form/simple convergence 1e-6 unless specified. Statistical gates predeclare seeds/sample counts, confidence method and tolerances. Store condition, residual and scale. Do not loosen a criterion because a test fails; investigate or revise spec with explicit owner-approved rationale.

## 5. Data, SDK, CLI and graphical product contract

### 5.1 Project and result storage

Use strict versioned JSON (`aether.control.project/1`) with a JSON Schema and semantic validator. UTF-8, no duplicate keys, no unknown core properties; extension properties only in namespaced `extensions`. IDs are immutable strings matching `[A-Za-z][A-Za-z0-9_-]{0,63}`. Unique within project namespaces; references resolve before compilation. Layout, theme, title and display units do not change simulation semantics. Canonical model digest excludes layout and timestamps but includes all effective parameters, graph, run config, solver and seed; exact project file digest also recorded. Use sorted keys, compact JSON, canonical finite numeric serialization documented for same Python version. A model change invalidates cached runs even if layout is unchanged. Save atomically using a temporary file in same directory then replace; never truncate original on validation or IO failure. Preserve original on migration, write a new copy, log source/target schema. Future major version reject with actionable message; do not strip unknown features to make import succeed.

Example valid conceptual fixture (the implementation schema must accept it verbatim, or record explicit ADR with equivalent migrated fixture):

```json
{
  "schema": "aether.control.project/1",
  "id": "first_order_loop",
  "title": "First order regulation",
  "models": [{"id":"plant","kind":"state_space","domain":"continuous",
    "A":[[-1.0]],"B":[[1.0]],"C":[[1.0]],"D":[[0.0]],
    "states":[{"name":"x","unit":"1","scale":1.0}],
    "inputs":[{"name":"u","unit":"1"}],"outputs":[{"name":"y","unit":"1"}]}],
  "graph": {
    "blocks":[
      {"id":"r","kind":"step","params":{"before":0.0,"after":1.0,"time_s":0.0,"unit":"1"}},
      {"id":"e","kind":"sum","params":{"signs":[1,-1],"unit":"1","width":1}},
      {"id":"c","kind":"gain","params":{"gain":[[2.0]],"input_unit":"1","output_unit":"1"}},
      {"id":"p","kind":"plant","params":{"model_id":"plant","x0":[0.0]}}
    ],
    "edges":[{"from":"r.out","to":"e.in0"},{"from":"p.out","to":"e.in1"},
             {"from":"e.out","to":"c.in"},{"from":"c.out","to":"p.in"}],
    "probes":["r.out","p.out","c.out"]
  },
  "run":{"sample_s":0.01,"duration_s":5.0,"seed":42,"solver":"zoh","rtol":1e-8,"atol_scale":1e-10},
  "layout":{"positions":{"r":[0,0],"e":[120,0],"c":[240,0],"p":[360,0]}},
  "extensions":{}
}
```

Support direct plant experiments with a graph assembled from templates; no alternative undocumented simulation path. Block type schemas: step, constant, ramp, sine, seeded_noise, gain, sum, saturation, unit_delay, integrator, pid, plant, probe (probe may be a graph-level list), state_feedback, observer and kalman (D2/D3 qualified combinations only). Source has no inputs; sum has explicit ordered ports; scalar shape is width=1; vector gain shape out×in; one incoming edge per required port; output fan-out permitted; no cycles of direct dependencies; input missing is error, never implicit zero. Plant accepts vector u, exposes y and optional stored state x as separate port; initial state explicit. PID accepts r,y and emits u; optional debug outputs raw, I, d, saturation. Observer input vector measurement and known u; output estimate stored under defined tick policy. Kalman specialized graph block must publish prior or correction semantics; controller feedback must be causal. Support only documented combinations, reject unsupported loop timing rather than infer.

Run directory `runs/<run-id>/`: `manifest.json`, `arrays.npz`, `metrics.json`, `diagnostics.json`, optional `figures/`, `video/`. Manifest includes schema, run ID, exact project/model digest, source file revision, engine version, dependency versions, platform, dtype, BLAS/thread count, clock, seed, solver and tolerances, parameter values, status and output member SHA256. Arrays names `time_s`, `state__<block>`, `signal__<block>__<port>`, all sample-major `[N+1,width]`, `valid__...` boolean masks if analysis data missing, no object dtype, no pickle. Complex values in NPZ native complex128 or paired real/imag columns in CSV; JSON uses null and status mask for undefined quantity. Frequency data separate named coordinates and units. CSV uses UTF-8, invariant decimal, explicit header with labels, time and column units; full precision via roundtrip-safe formatting. JSON results store metrics and metadata, not massive dense arrays. NPZ import checks uncompressed size/member count/compression ratio and names, no directory extraction; project size default 8 MiB, max elements across recorded arrays 20 million, graph <=500 blocks, n<=128 per model for v1, sample count<=1 million, limits can be explicitly reduced or raised in bounded headless config with preflight. Preflight actual worst-case arrays plus temporary copies; refuse unsafe allocation. Do not silently decimate scientific result; plot-only decimation marked in viewport.

### 5.2 Stable Python interface

```python
from aethercontrol import Project, RunConfig, load_project, save_project
from aethercontrol import validate, compile_graph, simulate, analyze, export_run
from aethercontrol.models import StateSpace, TransferFunction
from aethercontrol.analysis import discretize, frequency_response, lqr, place_poles
p = load_project("examples/first_order_loop.json")
report = validate(p)              # typed issues, no GUI
plan = compile_graph(p)          # raises structured error if invalid
result = simulate(plan, RunConfig(sample_s=.01, duration_s=5., seed=42))
export_run(result, "runs/first", formats=("npz", "csv", "json", "svg", "png"))
```

Define `Project`, `RunConfig`, `Diagnostic`, `CompiledPlan`, `RunResult`, `AnalysisResult`, `DesignResult`, `ExportManifest` dataclasses or equivalent typed immutable interfaces. `simulate` takes optional progress and cancellation callable from trusted Python SDK only; no project callback. No global current project. Expose `result.time_s`, read-only named arrays, metrics, `complete`, diagnostics and provenance. `analyze(model, request)` supports step/impulse/frequency/poles/ranks; design functions return gain, residual, assumptions, eigenvalues and diagnostics, not raw arrays only. Advanced `estimate`, `identify`, `solve_mpc` added in respective campaigns. Document public API version; keep backward-compatible additions; test examples using installed wheel. For any change to shape or time indexing, migration must be explicit, not hidden transpose. Invalid SDK calls raise domain-specific exception with structured diagnostic, not library traceback at CLI boundary.

### 5.3 CLI and install-facing commands

Console entry `aethercontrol`; `python -m aethercontrol` equivalent. CLI must work independently of Qt unless `studio` or render-specific Qt is requested. Commands:

```text
aethercontrol doctor [--json]
aethercontrol examples list
aethercontrol examples copy first_order_loop --out project.json
aethercontrol validate project.json [--json]
aethercontrol simulate project.json --out runs/first [--seed 42]
aethercontrol analyze project.json --model plant --kind bode --out runs/bode
aethercontrol design project.json --model plant --method lqr --config design.json --out design-result.json
aethercontrol sweep project.json --parameter graph.blocks.c.params.gain[0][0] --values 0.5,1,2 --out runs/sweep
aethercontrol export runs/first --format svg,png,csv,npz,json,mp4 --out exports
aethercontrol studio [project.json]
```

Paths are literal, no shell interpolation or `eval` of sweep expression. Define parameter path grammar using safe tokenization; index only explicitly supported numeric parameters, reject arbitrary object attributes. `doctor` reports version, CPU, dependencies, Qt availability and usable FFmpeg encoders; exit nonzero for required missing core, optional features listed as disabled. Machine-readable output on stdout when requested, logs stderr; no ANSI in JSON. Commands return clear exit codes defined above; preserve output directory on errors and use `--overwrite` explicit for replace. Install scripts must create venv and use locked dependencies and editable dev mode only when requested. Default launcher opens studio; CLI invocation from arbitrary working directory after install. No attempt to silently install system packages with elevated permissions.

### 5.4 Interactive studio and visual design

Professional engineering-workbench aesthetic rather than toy simulator: light/dark palettes, semantic signal colors, accessible contrasts, restrained accent, monospaced numeric labels, consistent scientific typography, keyboard shortcuts, dockable panes. Default 1440×900 layout: top toolbar (new/open/save/run/pause/cancel/export), left model and experiment browser plus block palette, central zoomable block diagram and plant viewport tabs, right inspector with parameter types/units, bottom synchronized plot dock and diagnostics. Layout remains usable at 1024×768 through collapsible panes. Diagram uses orthogonal wires with arrowheads, labeled ports, draggable blocks, alignment guides, selection and undo/redo; wire colors distinguish signal categories without using color alone. Drag from output to input validates direction, width, units and causality; invalid edge highlights reason and is not committed. Delete with confirmation only for destructive whole project operations; ordinary edits undoable. Pan/zoom independent of physical quantities. Keyboard navigation and accessible labels for controls.

Model editor has matrix grid with row/column labels, transfer polynomial editor and unit-aware numeric fields. Commit edits atomically; invalid field highlights issue, old valid model retained until corrected. State-space view shows A/B/C/D with n,m,p labels and eigenvalue marker; frequency analysis tab shows magnitude/phase and cursor values; pole-zero diagram marks stable region and boundary uncertainty. Root-locus plot only when actual data computed; negative-feedback convention and gain range visible. Experiment pane shows controller equation, current values, saturation indicator and comparison run selector. Add linked plots for reference/output, error, control effort, derivative/integral states, trajectories, estimation error and covariance bands. Axis labels and units mandatory; no misleading stacked plots or arbitrary smoothing. Time cursor scrubs all charts and scene from stored samples; playback speed does not alter simulated sample times. Plot decimation retains min/max extrema per pixel for display, exact values in exports and cursor readout. Scientific figure export uses same data, not a screenshot of compressed preview.

Animate physically meaningful representations: mass-spring with displacement, pendulum pivot and bob, DC motor rotor and angular speed, tank height for linearized demo, unicycle pose and path, block signal pulse along wires as a pedagogical overlay. Animate interpolation of stored state between samples; never imply that interpolated frames are solver steps. For angles use unwrapped trajectory, avoid wrap-induced jumps. Show real elapsed simulation time, parameter labels, trace and saturation. Export 720p/1080p with selectable 24/30 fps, deterministic frame timestamps `j/fps` mapped to sample interval; clip duration and final-frame convention documented. Render Qt/QPainter or Matplotlib Agg CPU offscreen with fixed layout, fonts installed/licensed and explicit DPI; SVG for vector diagram/plots, PNG for raster. MP4 through FFmpeg invoked as argv without shell; discover encoder; prefer libx264 if installed and licensing acceptable, otherwise explicitly selected compatible encoder such as MPEG-4 Part 2. Verify via ffprobe frame count/duration/size and decode sample frame. No fake `.mp4` containing still image. Missing encoder returns dependency error with install guidance, not success. Temporary assets cleaned after cancel or success. Export figure carries project digest/run ID in metadata sidecar; raw arrays remain exact.

### 5.5 Sibling integration contracts

AetherControl must work with zero sibling repos installed. Use opt-in versioned file exchange first, not cross-repo imports, no assumption their live schemas exist. `aether.exchange/1` envelope: `kind`, producer/version, project/run IDs and digests, coordinate/timebase, units, signal descriptors (`name`, `shape`, `dtype`, `unit`, `sample_axis`, interpolation), payload members relative paths and SHA256, provenance and limitations. Explicit format negotiation, no silent reinterpretation. Validate path confinement and size limits. Unknown version or unsupported kind yields structured error. In v1 export/import only verified kinds (time series, LTI model, table, figure/manifest); later K adapters can map actual sibling format once inspected. If sibling unavailable, prove standalone contract with local fixture and mark actual cross-repo interoperability UNVERIFIED. AetherGrid: sampled scalar/vector fields or network edge/state traces, no grid simulation assumptions. AetherMathStudio: matrices, eigenvalue datasets, symbolic equations as inert text, transfer coefficients and parameter sweeps. AetherScholar: evidence bundle, plots, method description, raw CSV and provenance; no automated scientific claim promotion. AetherPhysics: plant state/input trajectory, explicit coordinate frame, mass/units/sample rules and offline playback; no live actuator interface. AetherSignal: sampled time series, sample rate, units and resampling metadata; no alias-free claim absent filter evidence. AetherCircuit: discrete clock traces and declared logic-to-numeric mapping, unknown X/Z rejected or masked explicitly, never converted silently to zero. AetherAtlas/visual engines: camera/layout-independent scene descriptors and scientific figures/video via manifest, no Blender. K expands these contracts but must not break F3 fixtures.

## 6. Campaign execution graph and initial release

Every entry below is a distinct implementation packet. `Requires` defines direct dependencies (transitive implied), `Build` defines implementation scope, `Gate` defines mandatory executable acceptance, and `Adversary/evidence` identifies a falsifier and artifact. Individual acceptance tests must run against production code; analytic references should not share production transformation. Each packet starts with tests/contract, then implementation, scoped verification, falsification and repair. Pass only with observed artifacts; do not create empty functions for future packets. All A–F gates plus end-to-end installation and release matrix are required for v1.0. G–L remain documented but unimplemented until user authorizes expansion. No future feature toggle counts as a working feature. Tests and evidence files named by ID, e.g. `tests/oracle/test_b1_zoh.py`, `docs/evidence/B1.json`.

### Campaign A — Foundations and deterministic kernel

#### A1 — Repository and platform foundation
**Requires:** none; R01,R09. **Build:** inspect head, README, manifests, CI and user edits; create branch after permission. Establish src package, CLI entry, Python 3.11/3.12, required NumPy/SciPy/python-control, dev extras, ruff/pytest and basic type checking. Pin compatible dependency set by OS and Python, record licenses; headless import must not load Qt. Provide `doctor` and initial `--help`.
**Gate:** clean venv installs wheel and executes `python -m aethercontrol --help` and `doctor --json`; verify core imports on both target OSes in final CI. Wheel contains schemas/examples intended for distribution. **Adversary/evidence:** paths with spaces, missing optional Slycot/Qt, no internet after install; save manifest, versions and smoke logs. Do not create speculative microservices or cloud config.

#### A2 — Project schema, units and transactional persistence
**Requires:** A1; R02,R12. **Build:** strict parser, versioned schema and semantic validator; shape/domain/unit registry, ID resolution and atomic save. Distinguish invalid JSON from invalid scientific model. Enforce memory/file constraints and migration policy; implement exact semantic digest. **Gate:** supplied Section 5 fixture loads and roundtrips, same semantics digest after layout edit; changing gain changes digest; 20+ malformed fixtures (NaN, duplicate IDs/keys, unsupported schema, wrong dimensions, invalid sample rate, path traversal) rejected with field paths. Simulate replace failure and show original bytes preserved. **Adversary/evidence:** zero-length matrices and malicious compressed payload; property tests on finite roundtrip values.

#### A3 — Linear and nonlinear model definitions
**Requires:** A2; R02,R03. **Build:** immutable validated state-space and SISO transfer objects with explicit continuous/discrete clocks; static gain, mass-spring, motor and pendulum/unicycle parameters; trusted model registry. Normalize transfer denominator, preserve zero and proper feedthrough, provide exact shape interfaces. **Gate:** first-order transfer and equivalent state-space agree in response to three frequencies within 1e-10 scaled; static gain 2×3 handles n=0; invalid improper/zero-denominator model rejected; pendulum at hanging rest gives zero derivative; motor derivative matches hand calculation at fixed values. **Adversary/evidence:** scalar vs length-one vectors, inconsistent dt, nonfinite coefficients and near-zero leading denominator produce diagnostic not accidental broadcast.

#### A4 — Timebase, numerical utilities and result representation
**Requires:** A3; R03. **Build:** integer tick time, explicit ZOH, RK solver adapter, result builder and cancellation token. Implement shape-aware finite checks, resource preflight and deterministic per-source RNG. Distinguish complete and partial. **Gate:** 1 s at .01 s gives 101 samples exactly including endpoints, no extra update; .3/.1 accepted within tick tolerance, 1/.03 rejected; same seed/project/environment repeats identical sampled noise; cancellation returns valid prefix and complete=false. **Adversary/evidence:** extremely tiny Ts and huge N refused before allocation; unstable overflow returns failure; independent time/count calculation and recorded memory estimate.

#### A5 — Scientific oracle and gate infrastructure
**Requires:** A1–A4; R09,R11. **Build:** requirement ledger, independent analytic reference fixtures, pytest markers and scoped commands; central tolerance helper only for comparing data, not implementing reference dynamics. CI basic Linux and Windows core smoke; final matrix reserved F5. **Gate:** each A1–A4 mapped to executable test IDs and revision-bound results; intentionally inject wrong sign and verify tests detect it (temporary mutation or test-only fake candidate). All fixture files document derivation, exact assumptions and units. **Adversary/evidence:** demonstrate failure if oracle accidentally reads production output as expected; preserve counterexample and commands, no fake PASS.

### Campaign B — Linear analysis and sampled-data simulation

#### B1 — Exact held-input LTI propagation
**Requires:** A4,A5; R03. **Build:** augmented exponential discretizer and discrete tick step, cache immutable matrices per step; zero-state gain path and correct direct feedthrough output. Support singular A. **Gate:** scalar xdot=-2x+3u, constant u=1, x0=0 matches 1.5(1-exp(-2t)) at t=0..2; integrator A=0,B=1 follows x0+ut; double integrator position t²/2 and velocity t; discrete A=.8,B=1 matches geometric series. Tolerance 1e-9 relative+1e-11 absolute. **Adversary/evidence:** singular A, h→small, improper dtype and nonfinite exponential fail gracefully; compare to independent analytic formula, not cont2discrete again.

#### B2 — Step, impulse, initial and arbitrary forced response
**Requires:** B1; R03,R04. **Build:** response API with explicit time grid, initial state and source interpolation; use python-control for supported analyses, normalize array orientation. Record impulse Dirac weights separately for continuous direct feedthrough. **Gate:** G=1/(s+1) gives step 1-exp(-t), impulse exp(-t); G=2+1/(s+1) continuous impulse includes weight 2 and regular response unchanged; discrete unit impulse for A=.5,B=C=1,D=0 gives y[0]=0,y[1]=1; forced arbitrary held input agrees with scalar recurrence and nonzero initial state. **Adversary/evidence:** MIMO channel indexing and time vector nonuniform or ambiguous interpolation rejected or explicitly supported; no artificial finite spike.

#### B3 — Frequency response and Bode diagrams
**Requires:** B1; R04. **Build:** complex response via linear solves or library wrapper, scalar magnitude/phase, MIMO per-channel and singular-value plots, explicit Hz/rad/s and discrete Nyquist. Include masks for zero magnitude/singular frequency. **Gate:** 1/(s+1) at omega=1 has magnitude -3.0102999566 dB and phase -45 degrees; pure negative gain phase convention correct; discrete z=exp(j omega Ts) check against 1/(z-.5); MIMO diagonal gain singular values exact. **Adversary/evidence:** pole on axis, zero transfer and beyond Nyquist yield diagnostics/masks; verify plotted/exported values from raw complex result.

#### B4 — Poles, zeros, stability and rank analysis
**Requires:** A3,B3; R04. **Build:** continuous/discrete eigenvalue classification with boundary bands, pole-zero visualization data, SVD rank/conditioning, state vs transfer distinction. **Gate:** diag(-1,-2) stable; diag(1,-2) unstable; [[0,1],[0,0]] boundary/uncertain; discrete diag(.5,1.1) unstable; known controllable/observable double integrator ranks; hidden unstable state with canceled transfer still classified from A. **Adversary/evidence:** nearly defective or scaled systems trigger warning; unit circle poles never stable by finite trajectory; compare small matrix analytic eigenvalues and PBH examples.

#### B5 — Feedback interconnection, root locus and margins
**Requires:** B3,B4; R04. **Build:** scalar negative/positive feedback explicit, series/parallel algebra using library, root locus across declared gain grid, gain/phase crossover search with refinement and missing-crossing status. **Gate:** plant 1/(s+1), proportional K=2 yields closed pole -3 and DC gain 2/3; positive feedback K=2 yields unstable pole +1; L=2/(s+1) crosses unity at sqrt(3), phase margin 120 degrees within .1 degree; root locus of 1/(s+1) equals -(1+K) for tested gains. **Adversary/evidence:** multiple crossings, no crossing and pole-zero cancellation must not be summarized as unqualified stable; report contour/grid scope, verify selected cases analytically.

### Campaign C — Causal block systems and PID

#### C1 — Typed block registry and graph editor model
**Requires:** A2,A3; R02,R06. **Build:** source, gain, sum, saturation, delay, integrator, plant and probe definitions with input/output ports, dimensions, units and per-output direct dependencies. Validate edges and missing inputs, explicit source timing. **Gate:** valid two-input signed sum produces expected vectors; gain maps declared 2→3 width; duplicate destination, missing source and invalid shape/unit are rejected; output fan-out is legal. **Adversary/evidence:** malicious unknown block or callback string rejected before execution; canonical graph sorting independent of file order, no hidden global registry mutation.

#### C2 — Compiler, causality and scheduling
**Requires:** C1,B1; R02,R03. **Build:** derive instantaneous dependency graph at port granularity, SCC detection, stable topological schedule; split state-output and next-state stages, commit simultaneously. Reject instantaneous cycles even if stateful. **Gate:** delayed loop compiles and yields hand-computed recurrence; feedback through D=0 plant accepted; D!=0 feedthrough cycle rejected with cycle witness; two integrators in cascade use old-state outputs, not sequential update; 30 randomized permutations of graph node order produce equal outputs. **Adversary/evidence:** self-loop and disconnected blocks, mixed port dependencies and invalid delay duration; independent small graph schedule oracle.

#### C3 — End-to-end discrete and sampled continuous networks
**Requires:** C2,A4,B2; R03. **Build:** run sources and graph clock, exact LTI hold, nonlinear RK hold adapter, probe arrays and diagnostics. Support step/ramp/sine/noise, explicit time conversion and initial state. **Gate:** Section 5 fixture sampled proportional loop follows x[k+1]=(exp(-Ts)-2(1-exp(-Ts)))x[k]+2(1-exp(-Ts)); compare 501 samples to independent scalar recurrence. Continuous nonlinear unicycle with constant v,w matches analytic circular trajectory to 1e-6. **Adversary/evidence:** graph mutation during run has no effect; source at exact tick and final tick correct; missing measurement or nonfinite model state fail with partial prefix.

#### C4 — PID with derivative filtering and anti-windup
**Requires:** C3; R05. **Build:** recurrence from Section 4.4, internal actuator clamp, optional clamping/back-calculation, initialization, diagnostics and debug probes. Expose sample time and gains; reject invalid bounds/tau. **Gate:** manually tabulated 10-step reference, measurement and saturation sequence matches all PID state values within 1e-11; derivative-on-measurement yields no setpoint kick for constant measurement; saturation with back-calculation reduces integral magnitude relative to same no-antiwindup fixture; negative integral increment uses sign-correct conditional rule. **Adversary/evidence:** Ki=0,Kd=0, initial nonzero I, negative gains, large step, saturation reversal; don't compare only final output.

#### C5 — Tuning, sweeps and response metrics
**Requires:** C4,B5; R05,R06. **Build:** bounded grid sweep of PID gains with same plant/clock and metric definitions, progress and cancellation; rank feasible candidates by explicit weights and show Pareto tradeoffs or table. Unstable/incomplete runs cannot win by short data. **Gate:** hand-computed constant/step metrics, zero-step undefined, nonsettling trace null; sweep of 3 gains exactly matches 3 standalone runs, ordering stable with deterministic ties; tune a declared first-order example and show selected gain and objective recomputation. **Adversary/evidence:** saturation and diverging trial, invalid path, excessive grid count; save all trial statuses and not just winner.

### Campaign D — State feedback, estimation and experiments

#### D1 — Pole placement and LQR design
**Requires:** B4,C3; R05. **Build:** continuous/discrete design API via SciPy, Q/R validation, residual/PSD/stability checks, desired-pole assignment; state feedback block and reference equilibrium helper. **Gate:** scalar CARE A=0,B=1,Q=R=1 gives P=K=1; discrete A=B=Q=R=1 gives P=(1+sqrt(5))/2 and K=P/(1+P); double integrator assigned -2,-3 yields actual poles within 1e-8; evaluate sampled poles separately. **Adversary/evidence:** unstable uncontrollable mode, R singular, repeated infeasible poles and unattainable equilibrium; do not accept library result without residual.

#### D2 — Luenberger observer and observer feedback
**Requires:** D1,C2; R05. **Build:** discrete predictor observer, model and measurement mapping, observer pole placement duality, expose estimate and error in simulation. Define estimate output as stored xhat to avoid hidden direct loop. **Gate:** scalar A=.8,C=1,L=.3 gives e[k]=.5^k e0 with exact noiseless model; double integrator observer poles match target; estimated-state feedback trace reproduced by independent augmented closed-loop recurrence. **Adversary/evidence:** unobservable unstable mode, mismatched model/measurement shapes and inconsistent D; no use of true state in estimated-state controller.

#### D3 — Linear Kalman filter and noise experiments
**Requires:** D2,A4; R05. **Build:** predict/update Joseph form, Cholesky/solve innovation, PSD diagnostics, missing measurement skip, deterministic simulated process and sensor noise streams; use D=0 estimator feedback initial contract. **Gate:** scalar prior P=1,R=1 gives K=.5, posterior P=.5, z=2 from xhat=0 gives xhat=1; 1000-step covariance symmetry/PSD to scale tolerance; seeded Gaussian ensemble of at least 200 trials shows RMSE improvement over raw measurement for declared scalar random walk (report paired mean and bootstrap CI, gate upper 95% CI of difference<0). **Adversary/evidence:** R non-PD, Q non-PSD, missing reading and huge covariance scale; statistical fixture preregistered, no seed cherry-picking.

#### D4 — Physical and robotics simulation library
**Requires:** C3,C4,D1; R03,R05. **Build:** mass-spring, DC motor, first-order thermal, pendulum and unicycle templates with explicit equations, units and valid ranges; proportional/PD or state feedback simulations where appropriate, no hardware connection. **Gate:** zero damping spring energy drift bounded 1e-6 relative over 10 periods at high accuracy in nonlinear oracle or exact LTI path; DC motor steady speed agrees analytic electrical/mechanical balance; pendulum small-angle period agrees within .5% at .05 rad; unicycle straight and circular analytic trajectories. **Adversary/evidence:** l/m/J/L zero, wrong angle convention and actuator limits; diagrams use stored states only.

#### D5 — Editable experiment gallery and comparative runs
**Requires:** D1–D4,C5; R03,R05,R06. **Build:** at least twelve editable fixtures: first-order step, second-order damping, RLC-equivalent transfer, sampled delay, PID saturation, motor speed, spring position, pendulum swing-down, LQR double integrator, observer, noisy Kalman and unicycle path. Each includes explanation, inputs, analytic expectation or model-specific invariant, units, run settings and limitations. **Gate:** all twelve load/run through same public simulator in headless CI; editable parameter produces changed trajectory verified in at least one test per template; comparison aligns only identical clock/unit or explicit interpolation with provenance. **Adversary/evidence:** no stored pre-rendered traces as live output; verify fixture expected values independent of current generated plots.

### Campaign E — Scientific desktop studio

#### E1 — Workspace, model editor and project lifecycle
**Requires:** A2,D5; R06. **Build:** PySide6 main window, model browser, matrix/transfer editor, experiment gallery, undo/redo, save/open/new, dirty state, accessible menu and shortcuts. Separate UI state and logical models. **Gate:** offscreen Qt test opens fixture, edits gain, validates and saves; reload verifies exact semantics and undo restores old digest; manual Windows and Ubuntu desktop smoke at F5. **Adversary/evidence:** invalid edits do not mutate saved project, cancel open/save dialogs preserve state, path Unicode and window resize; capture actual UI screenshot as evidence, not an illustration.

#### E2 — Interactive block diagram canvas
**Requires:** E1,C2; R06. **Build:** QGraphicsScene nodes and ports, orthogonal wire routing, drag/drop, zoom/pan, connection validation, inspector and graph undo/redo. Show cycle witness. **Gate:** test constructs source→gain→plant and feedback, compiles and matches CLI result; attempted incompatible edge leaves graph unchanged; drag/resize only updates layout digest, not semantic digest. **Adversary/evidence:** overlapping nodes, deleting connected block removes or rejects dangling edges transactionally, keyboard navigation; actual render at 1024×768 with labels legible.

#### E3 — Linked plots, analysis and data inspection
**Requires:** E1,B5,D3; R04,R06. **Build:** PyQtGraph charts for time, error, effort, covariance, Bode, poles/root locus; linked cursor and run compare, axis units and diagnostic badges. Min/max display decimation, actual data lookup. **Gate:** cursor at known tick matches NPZ values; Bode plot point at omega=1 matches B3; state uncertainty band uses sqrt(P diagonal), not variance as std; decimation preserves extrema on spike fixture. **Adversary/evidence:** zero magnitude mask, partial run and missing metric visible; UI never shows old plot as current after model change without stale marker.

#### E4 — Physical animations and timeline
**Requires:** E3,D4; R06,R07. **Build:** CPU painter scenes for motor, spring, pendulum, tank and unicycle, timeline scrub/play/pause/speed, consistent world scale, state labels and signal overlay. Render from recorded arrays; interpolation rule explicit. **Gate:** known pendulum theta=pi/2 places bob right of pivot per coordinate convention; motor angle integrates recorded omega with documented numerical rule; unicycle pose at known time matches trajectory; 60 rendered frames vary for moving fixture, fixed camera transform deterministic. **Adversary/evidence:** angle wrap, zero motion, very large display coordinates and resizes; compare scene geometry analytically, no cosmetic motion detached from state.

#### E5 — Worker, responsive operation and studio polish
**Requires:** E2–E4; R06,R09. **Build:** worker jobs, immutable snapshots, progress, cancellation, run IDs and resource caps; coherent theme, docs/help and keyboard shortcuts. **Gate:** inject slow job; UI timer continues, cancel produces prefix within 250 ms at next bounded chunk excluding noninterruptible solver call; late result from old revision discarded; no widget access from worker. Run 20 successive start/cancel/open cycles without orphan workers or increasing live objects beyond documented bound. **Adversary/evidence:** close during export, stale result, repeated clicks and disk error; test time budgets in controlled environment, report actual interactive smoke.

### Campaign F — Export, interoperability and initial release

#### F1 — Public SDK and CLI completeness
**Requires:** D5,E5; R07. **Build:** all Section 5 commands and typed SDK, documented examples, stable diagnostics and machine output, package entry points. **Gate:** installed wheel in isolated directory runs examples copy, validate, simulate, analyze, design and sweep; compare SDK and CLI arrays exactly within same deterministic environment; malformed project exit 2, unsupported exit 3, nonfinite run exit 4; `--json` parses without log contamination. **Adversary/evidence:** arbitrary cwd, spaces and Unicode in paths, existing output protected; no GUI imported by headless commands.

#### F2 — Scientific export and video encoding
**Requires:** E4,F1; R07. **Build:** manifest, CSV, NPZ, JSON, SVG, PNG and MP4 export, exact values and metadata, deterministic rendering, FFmpeg discovery and frame verification. **Gate:** parse CSV and NPZ back and compare arrays/time/units; SVG valid XML with labels; PNG dimensions and nonblank content; 2 s at 30 fps produces 60 frames with declared final-frame policy, ffprobe and decoded frames valid; differing moving frames. **Adversary/evidence:** absent encoder, invalid output path, cancellation and filename injection; no shell, no misleading success. Record actual encoder and license notice.

#### F3 — Aether exchange v1
**Requires:** F1,F2; R08. **Build:** common envelope, matrix/model and time-series export/import, scientific evidence manifest, fixtures for Grid, MathStudio, Scholar, Physics and Signal. Treat other engines as external peers. **Gate:** local roundtrip verifies exact arrays, dtype, sample axis and units; corrupt digest/unknown version/unsafe member rejected; absent sibling leaves own product fully functional; independently inspect manifest with plain Python. **Adversary/evidence:** incompatible sample rate, unspecified units, wrong coordinate frame; actual sibling verification only when real implementation inspected and run, otherwise UNVERIFIED.

#### F4 — Installation, offline and operational safety
**Requires:** F1–F3; R01,R12. **Build:** Windows PowerShell and Ubuntu shell scripts, venv, locked requirements, optional offline wheelhouse, doctor and FFmpeg instructions, atomic project/output safety and dependency notices. **Gate:** clean platform runner executes documented natural install and launch; isolated offline run with prepared wheelhouse produces full experiment and PNG; MP4 on lane with installed supported encoder; scan no runtime network requests or real actuator API. **Adversary/evidence:** no admin, readonly output, missing dependency and repeated installation; preserve existing project files, report exact unmet prerequisite instead of falsely green.

#### F5 — Release integration and evidence closure
**Requires:** A1–F4; R09,R11. **Build:** full CI matrix, scientific oracle suite, UI integration and actual platform smoke, README and tutorials, benchmark reports, release candidate manifest and requirement ledger. **Gate:** all 30 packet gates observed on candidate revision or explicit blocker; Windows and Ubuntu supported Python matrix green, no skipped required tests, full twelve example runs, export decode, installed wheel and offline verification. Review numerical independent fixtures and all known failures. **Adversary/evidence:** run fresh checkout, prove tests fail on injected sign/clock error; audit artifacts and CI SHA; no merge or release without explicit authority. If any hard gate is unverified, v1.0 is a candidate with named gaps, not completed release.

## 7. Advanced expansion campaigns G–L

The expansion sequence assumes a verified F5 baseline. Every later campaign inherits original scientific, portability and offline invariants. Each package can be independently installed and tested. Default user interface enables a feature only when its implementation and required dependencies are present; do not make a missing optional backend break basic projects. Release one campaign at a time with a branch-scoped ledger and rerun affected baseline tests; no merge without authority. Proposed gates below are requirements, not measured results.

### Campaign G — Estimation, identification and uncertainty

#### G1 — Multichannel estimation and measurement scheduling
**Requires:** F5,D3; R05,R10. **Build:** timestamped discrete measurements, channel masks, measurement covariance submatrix, independent channel units, event ordering and predict/correct phases. Missing channels skip only their corresponding update; all missing equals prediction. Support fixed rate in G1; unequal clocks wait for I1. **Gate:** correlated 2-channel linear Gaussian observation gives same posterior as independently evaluated conditional Gaussian block formula within 1e-10 scaled; one missing channel matches scalar submodel; all missing P=Pminus. **Adversary/evidence:** out-of-order time, repeated measurement ID, singular innovation and invalid masks rejected; covariance remains symmetric PSD on seeded long run, no hidden reset.

#### G2 — Extended Kalman filtering and nonlinear Jacobians
**Requires:** G1,D4; R05,R10. **Build:** EKF with discrete transition f and measurement h, Jacobian providers (analytic or central finite difference with state-scaled step), Joseph update and documented local-linearization limits. Angle innovations wrapped where sensor declares periodicity. **Gate:** linear f,h reproduces D3 posterior; analytic pendulum/discrete unicycle Jacobian agrees with finite difference to 1e-5 scaled away from wrap; simulated angular sensor crossing ±pi gives short innovation, not 2pi jump. **Adversary/evidence:** non-differentiable point, unobservable motion and excessive covariance; report approximation and divergence, do not claim globally optimal nonlinear filter.

#### G3 — Unscented filtering and offline smoothing
**Requires:** G2; R05,R10. **Build:** opt-in FilterPy adapter or transparent sigma-point transform, declared alpha/beta/kappa, PSD square root, periodic mean handling, RTS smoother for linear models, stored cross covariance and posterior history. Separate causal filter and retrospective estimates. **Gate:** linear sigma-point transform reproduces exact Gaussian moments within 1e-9; 1D RTS result matches direct Gaussian conditioning of a 5-step trajectory; smoother covariance no greater than filtered covariance in linear fixture within numerical tolerance. **Adversary/evidence:** negative weights, near singular covariance and zero time interval; fail diagnostic rather than undocumented jitter; smoothing never fed to causal controller as future knowledge.

#### G4 — System identification and validation datasets
**Requires:** F5,B2; R04,R10. **Build:** ARX discrete SISO least squares with explicit lag/sign convention, held-out chronological validation, excitation/rank check, estimated residual and model conversion; first-order continuous step fit using bounded SciPy least_squares. No arbitrary order search without declared bounds. **Gate:** noiseless ARX y[k]=.7y[k-1]+.2u[k-1] recovered to 1e-9 with persistent excitation; held-out prediction on independent sequence matches within 1e-8; noisy fixture reports parameter uncertainty/validation error; constant unexciting input flags rank deficiency. **Adversary/evidence:** data leakage, irregular timestamps and nonfinite rows; identify delay correctly, distinguish one-step prediction from free-run simulation, record train/test indices.

#### G5 — Monte Carlo experiments and calibration reports
**Requires:** G1–G4,C5; R03,R09,R10. **Build:** bounded parameter/noise ensembles with seeded independent streams, sensitivity tables, RMSE/NIS/NEES where known truth and Gaussian assumptions apply, empirical intervals, raw replicate outputs and confidence intervals. Specify missing/failure denominators. **Gate:** 1000 scalar Gaussian draws with known variance produce reproducible summary; compare confidence interval coverage using predeclared binomial acceptance interval; paired comparison recomputes from saved raw replicates; sample order does not change RNG mapping. **Adversary/evidence:** unstable and failed replicates included, no dropping outliers or seed selection; report intervals as empirical, not guaranteed robust bounds. Run F5 regression subset and publish G ledger.

### Campaign H — Optimal control and model predictive control

#### H1 — Finite-horizon linear quadratic control
**Requires:** G5,D1; R05,R10. **Build:** finite-horizon discrete Riccati recursion with terminal cost, time-indexed gains and cost-to-go; tracking via affine reference augmentation or explicit error dynamics. Validate Q/R/terminal matrices and horizon. **Gate:** scalar A=B=Q=R=1, terminal P_N=1 gives last K=.5; small N sequence matches direct unconstrained quadratic minimization to 1e-9; computed cost equals sum of actual stage and terminal costs. **Adversary/evidence:** zero horizon explicitly handled, non-PD R and wrong terminal shape rejected; finite horizon does not establish infinite-horizon stability.

#### H2 — Linear MPC formulation and solver adapter
**Requires:** H1; R05,R10. **Build:** sparse QP for x0..xN,u0..uN-1, dynamics equality, input/state bounds, optional terminal cost and previous-input rate constraints; OSQP extra, optional CVXPY model comparator. Use objective factor 2 consistent with solver's half-quadratic form; document decision ordering and dimensions. **Gate:** unconstrained short horizon matches H1 within 1e-5; scalar one-step bound optimum equals analytical clipped optimum; original-unit primal residual <=1e-6 scaled and objective verified independently on small feasible grid/KKT conditions. **Adversary/evidence:** infeasible initial state, conflicting bounds and solver max iterations produce explicit status; no vector accepted on failure, distinguish feasible suboptimal from optimal.

#### H3 — Receding-horizon controller and actuator policy
**Requires:** H2,C3; R05,R10. **Build:** solve at each sample using measured/estimated state, apply first input only, warm start optionally, shift horizon, log solver status, iteration and wall time. Simulation stops by default on infeasible solve; optional explicit hold-last or zero input fallback labeled nonoptimal and not safety-certified. **Gate:** constrained double integrator tracks feasible target over 100 ticks, all actual inputs within 1e-6 of bounds, model prediction matches independently computed next state; forced infeasibility invokes selected fallback and logs exact tick. **Adversary/evidence:** stale solution, mismatch between requested and applied action, target jump, disturbance-induced violation; report actual state constraint violations rather than clipping state.

#### H4 — Tracking, soft constraints and feasibility analysis
**Requires:** H3; R05,R10. **Build:** equilibrium/target feasibility solve, input increment penalties and slacks on explicitly soft state constraints with nonnegative slack and documented linear/quadratic penalties; hard input bounds never softened silently. Optional terminal constraints with explicit applicability. **Gate:** scalar target beyond actuator authority reports infeasible steady target; soft-bound fixture produces independently checked minimal slack and hard input respected; increasing a common nonnegative slack penalty weight with all other terms fixed yields nonincreasing optimal value of the corresponding unweighted slack penalty function. **Adversary/evidence:** zero penalty, contradictory hard bounds, finite horizon end effects; no recursive feasibility claim without theorem conditions and evidence.

#### H5 — MPC studio, diagnostics and comparative benchmark
**Requires:** H1–H4,E5; R06,R09,R10. **Build:** MPC configuration panel, predicted horizon, actual path, active bounds, feasibility diagnostics and solver time chart; compare PID/LQR/MPC under same state, disturbance, clock and physical constraints. **Gate:** edit horizon and bounds in GUI, prediction and applied input verified from solver logs; user can reproduce comparison CLI; missing OSQP disables MPC with explicit install guidance but base suite passes. Record p50/p95 solver latency and residual distributions on prespecified workloads. **Adversary/evidence:** do not rank controllers with different actuator limits or incomplete runs; compare OSQP cold/warm runs fairly, no speedup claims without matched settings. H closure regression.

### Campaign I — Multirate, hybrid and nonlinear control

#### I1 — Integer-clock multirate scheduling
**Requires:** H5,C2; R02,R03,R10. **Build:** base tick integer lattice, block sample period integer multiple and phase, explicit hold/downsample bridge, timestamped execution and stable priority. Reject noncommensurate periods unless user explicitly chooses representable rational clock with error budget. Direct dependencies evaluated for each active schedule; inactive outputs held, states unchanged. **Gate:** source 1 ms, controller 10 ms, plant 2 ms fixture matches manual event table for 100 ms; fast-to-slow sampling reads exact declared ordering; same graph serialization permutations identical. **Adversary/evidence:** simultaneous events, phase offset, zero period, LCM overflow and instantaneous cycles on active ticks; no approximate clock drift.

#### I2 — Hybrid modes and event localization
**Requires:** I1,C3; R03,R10. **Build:** trusted hybrid plant registry with guards, reset maps, direction and priorities; integrate to event within held input interval, resume with new mode, cap event count, document simultaneous event order. Add relay/hysteresis and bouncing mass demonstration. **Gate:** analytic falling mass impact time sqrt(2h/g) within 1e-7 s for declared solver tolerance; restitution velocity sign and energy ratio e²; hysteresis avoids rapid switch in declared fixture. **Adversary/evidence:** grazing, initial guard zero, chattering/Zeno and simultaneous guards produce bounded diagnostic, no infinite event loop; validate post-reset state and record every event.

#### I3 — Equilibria, local linearization and gain scheduling
**Requires:** I2,G2; R04,R05,R10. **Build:** equilibrium solve with residual in physical units, Jacobians A/B/C/D via analytic/finite-difference or trusted SymPy template; schedule gains over operating points with declared interpolation and range. **Gate:** pendulum hanging A21=-g/l, upright +g/l within 1e-6; motor equilibrium agrees D4; compare nonlinear small perturbation and linear prediction, error decreases quadratically for smooth model where second-order term nonzero or upper bound holds. **Adversary/evidence:** multiple equilibria, invalid root, non-smooth saturation and extrapolation; frozen-point stability does not imply scheduled global stability.

#### I4 — Nonlinear simulation, phase portraits and Lyapunov checks
**Requires:** I3; R04,R06,R10. **Build:** 2D phase vector fields, trajectories, equilibrium classification and user-selectable trusted Lyapunov candidates, numerical derivative along vector field; no arbitrary code evaluation. Add pendulum energy and nonlinear oscillator. **Gate:** harmonic oscillator energy derivative zero analytically and within 1e-9 at sampled points; damped pendulum dE/dt=-b theta_dot²; phase arrows agree with actual derivative at test coordinates. **Adversary/evidence:** local vs global region, singular candidate, discontinuity and sparse samples; sampled nonpositive derivative is evidence only, not a proof of Lyapunov stability.

#### I5 — Nonlinear tracking and simulation-only robotics
**Requires:** I1–I4,H5; R05,R06,R10. **Build:** unicycle waypoint and reference tracking with bounded v/omega, differential-drive kinematic mapping, trajectory reference interpolation and frame transform; optional bounded nonlinear optimization adapter only if independently qualified (not mandatory for I5). **Gate:** straight-line path from declared initial error converges below 0.05 m and 0.05 rad by 20 s under specified gains and limits; circular path tracked within predeclared tolerance fixture, motor mapping v=(vr+vl)/2, omega=(vr-vl)/wheelbase checked. **Adversary/evidence:** unreachable waypoint, wheelbase zero, angle wrap, command saturation; no collision avoidance or hardware safety claim. I regression and exact configuration in fixture.

### Campaign J — Robust control, optimization and verification

#### J1 — Robustness sweeps and uncertainty models
**Requires:** I5,G5; R04,R10. **Build:** interval/finite parameter sets and seeded distributions, sensitivity and worst observed performance, distinguish structured variations and additive disturbance, no guarantee over continuous interval from finite sweep. **Gate:** analytic scalar closed pole for parameter a∈[-2,-1] and fixed feedback reproduced at endpoints and 100 grid points; unstable interior example test catches endpoint-only false inference; stored worst case matches independent table reduction. **Adversary/evidence:** correlations, omitted failed cases, unbounded uncertainties; label sampling coverage and unknown unsampled worst case.

#### J2 — Sensitivity, complementary sensitivity and loop shaping
**Requires:** J1,B5; R04,R10. **Build:** S=1/(1+L), T=L/(1+L), input/control sensitivity with explicit sign and channels, frequency weighting and approximate peak over grid. MIMO use matrix solve and singular values, not elementwise reciprocal; expose sampled peaks. **Gate:** S+T=1 at regular SISO points within 1e-10; constant MIMO feedback fixture matches analytic inverse; first-order loop peak and asymptotic limits checked. **Adversary/evidence:** singular feedback, near resonance missed by coarse grid, unstable internal modes; never label sampled maximum exact H-infinity norm without certified method.

#### J3 — Convex stability certificates for supported linear classes
**Requires:** J2,D1; R04,R09,R10. **Build:** continuous/discrete Lyapunov equation solver and certificate checker with P positive definite, residual and scale-aware eigenvalue bound; optional SDP adapter only for explicitly specified uncertainty polytopes. Do not rely on solver status alone. **Gate:** A=-2, Q=1 gives P=.25; discrete A=.5,Q=1 gives P=4/3; independently evaluate strict inequality and reject candidate P for unstable A. If common P verified at all affine continuous-time vertices, document convexity argument and strict margins; otherwise no robust certificate. **Adversary/evidence:** semidefinite/ill-conditioned P, marginal A, approximate inequality tolerance cannot manufacture strictness.

#### J4 — Multiobjective controller optimization
**Requires:** J1,J2,C5,H5; R05,R09,R10. **Build:** deterministic bounded search and optional SciPy optimizer, objectives tracking, effort, saturation, robustness penalties, explicit feasibility and held-out scenarios. Preserve all trials, Pareto fronts and budget; no model hidden in tuning UI. **Gate:** known convex scalar test finds analytic optimum within 1e-5; Pareto nondominance verified by independent O(n²) check; selected gain re-evaluated on separate scenario seeds, report any degradation. **Adversary/evidence:** optimizer failure, invalid objective weights and repeated evaluation, no tuning on held-out evaluation; no global-optimality claim for nonconvex controller design.

#### J5 — Reproducible scientific assurance report
**Requires:** J1–J4,G5; R09,R10. **Build:** evidence report generator for equations, model assumption, solver, tests, margins, failure cases, plots, uncertainty and provenance; compare analytic certificate vs numerical sample explicitly. **Gate:** report links every claim to raw arrays and exact manifest, recompute at least 5 metrics independently, unknown stability remains unknown; invalidated run digest prevents stale report promotion. Export Markdown plus figures and CSV. **Adversary/evidence:** forged metric, deleted trial and changed project hash, missing proof conditions; report must expose all. J closure and baseline regression.

### Campaign K — Ecosystem federation and scientific communication

#### K1 — AetherPhysics and robotics model exchange
**Requires:** J5,F3,I5; R08,R10. **Build:** inspect actual AetherPhysics schema, implement versioned adapter for mass-spring/pendulum or sampled trajectories with frame, unit and time mapping. Offline data only; no direct hardware or implicit co-simulation. **Gate:** common pendulum fixture maps initial angle, gravity, mass and length, compare both independent engines when available under same solver tolerances; otherwise golden protocol fixture only and cross-engine gate UNVERIFIED. **Adversary/evidence:** incompatible angle zero, torque vs force, sample interpolation and missing units rejected; verify digest and original input preserved.

#### K2 — AetherMathStudio and AetherGrid
**Requires:** K1,F3,B4; R08,R10. **Build:** matrix and graph exchange for state-space systems, eigenvalues, controllability spectra and network signals; adapter inspection before mapping actual sibling formats. Declare node order, directed weighted edges and dimensions. **Gate:** known 3×3 matrix and graph fixture roundtrip with exact ordering and complex eigenvalues; if real peer available run both exporters/importers and compare scientific values. **Adversary/evidence:** index base, sparse/dense semantics, incompatible units or unknown schema; no transposition merely to fit shape. Keep peer absence nonfatal to local application but report real integration missing.

#### K3 — AetherSignal and AetherCircuit interoperability
**Requires:** K2,I1; R08,R10. **Build:** time-series import/export, explicit resampling using SciPy polyphase filter where appropriate, digital logic value mapping with validity mask, sample alignment and provenance. Distinguish discrete signal hold and bandlimited reconstruction. **Gate:** sine below target Nyquist survives resampling within documented passband tolerance; above-Nyquist fixture attenuation measured against specified filter response; X/Z circuit samples preserved mask or rejected. **Adversary/evidence:** off-grid timestamps, aliasing, missing channels, clock phase offset and binary-to-analog scaling; never invent actual sibling compatibility.

#### K4 — AetherScholar evidence packages and publications
**Requires:** K3,J5; R08,R10. **Build:** portable report bundle with equations, model/project, manifest, raw arrays, figures, reference links and reproducibility commands. Schema version negotiation and detached hashes; source data read-only. **Gate:** clean offline environment regenerates report values from package; independent verifier catches modified payload; actual AetherScholar ingestion smoke if accessible. **Adversary/evidence:** missing provenance, bad citation path and stale results; no auto-generated empirical claim beyond measured evidence, no automatic publication.

#### K5 — Scientific film and presentation pipeline
**Requires:** K4,E4,F2; R06,R07,R08,R10. **Build:** multi-scene storyboard schema with fixed camera, trace overlays, annotations, comparative experiments and chapter markers. CPU-only rendering, optional manifest adapters to AetherMotion/AetherCartoon visual tools only after schema inspection. **Gate:** 20 s 1080p comparison film with three real scenes, correct frame count, synchronized simulation timestamps, readable labels and decoded frames; numeric overlay compared against run arrays at selected frames. **Adversary/evidence:** missing scene, mismatched time domains and variable frame rate, cancellation and disk budget; no false data interpolation. K regression and actual artifact evidence.

### Campaign L — Performance, extended solvers and advanced release

#### L1 — Profiling, memory and sparse execution
**Requires:** K5,F5; R09,R10. **Build:** profile model stepping, graph scheduling, copies and plot/export, use immutable matrix caching and vectorized output assembly; sparse adapters for suitable linear state-space operations. Do not replace exact ZOH with Euler to improve latency. **Gate:** dense/sparse eligible model comparisons within 1e-9 scaled, cache invalidates for A/B or Ts changes; report RSS and time on defined dense/sparse workloads, including cache-cold. **Adversary/evidence:** sparse exponential densification, pathological graph and memory limits; reject unsupported workload rather than promise scaling.

#### L2 — Parallel sweeps and optional acceleration
**Requires:** L1,G5; R03,R09,R10. **Build:** bounded process pool for independent runs, worker-specific deterministic seed mapping, resource budgets; optional CuPy/Numba backend for measured array/sweep bottlenecks only, capability detection and explicit backend selection. CPU always supported, GPU feature gated independently. **Gate:** serial and parallel trials identical in deterministic same-environment fixtures; order-independent results, cancellation joins workers; accelerated result passes numerical parity and end-to-end benchmark including transfers before promotion. **Adversary/evidence:** unavailable GPU, driver errors, nondeterministic reductions and oversubscription; no silent precision downgrade, no claim of GPU speedup without measurements.

#### L3 — Advanced nonlinear MPC adapter
**Requires:** L2,H5,I3; R05,R10. **Build:** optional CasADi or SciPy-based bounded nonlinear optimal control for a declared smooth unicycle/pendulum model, explicit discretization, cost, bounds, initial guess and solver status. Reuse trusted optimizer; no general nonconvex guarantee. **Gate:** nonlinear formulation restricted to linear-quadratic fixture matches H2 within declared solver tolerance; unicycle small horizon trajectory constraints checked by independent replay and original dynamics residual; record stationarity/constraint residual and local solution status. **Adversary/evidence:** infeasible target, bad initial guess, solver iteration/time limits, differing discretization; fail or explicit fallback, do not claim global optimum or real-time.

#### L4 — Reproducibility, cross-backend numerical audit and stress
**Requires:** L1–L3,J5; R09,R10,R11. **Build:** expanded oracle library, high-precision mpmath or analytic fixtures, metamorphic scaling/similarity transformation, process/timebase stress, regression across optional extras and platform locks. **Gate:** state transformation x'=Tx produces same physical output for well-conditioned invertible T (transform matrices and x0); input/output scaling maps gains and plots correctly; 100 seeded small random stable LTI cases satisfy independent exponential-series or high-precision response tolerances. **Adversary/evidence:** near-defective T and stiff systems, missing optional backend, corrupted metadata; verify actual scientific contracts not snapshot equality alone.

#### L5 — Advanced integration, release and evidence audit
**Requires:** G1–L4; R01–R12. **Build:** full advanced CI matrix with core-only and extras lanes, installed package, reproducible wheelhouse, docs and examples for every enabled feature, provenance ledger, benchmark reports and compatibility migration from v1.0. **Gate:** all 60 gates closed with actual evidence or reported blocker; original A–F suite intact; cross-platform GUI/exports, missing optional dependency behavior, all advanced demos reproducible; independent review of numerical and license boundaries, no hardware capability. **Adversary/evidence:** downgrade/read unsupported version, package missing resource, stale branch results; audit exact commit and artifacts, do not call production/SOTA or ship/merge without separate authority. Release candidate includes all residual limitations and action owners.

## 8. Verification strategy and performance qualification

Verification hierarchy: closed forms and hand-computed small examples first; independent alternate formulation second (e.g. scalar recurrences versus block compiler, direct Gaussian conditioning versus Kalman, brute enumeration or KKT for small QPs); high-precision numerical reference where analytic unavailable; metamorphic/property tests for structural invariants; integration tests for serialization, UI and CLI; actual target platform operation. Python-control and SciPy may share numerical routines: matching them does not create independent evidence. A FilterPy wrapper and a direct FilterPy call do not constitute independent verification. Record dependency roots and whether a second checker is analytically independent or merely a differential regression. For nonlinear dynamics, use convergence studies with h/tolerance refinement and compare in stated regime; one matching trajectory is not proof of global accuracy. For stochastic validation preregister sample counts, seeds and thresholds before execution. Preserve failing seeds and minimal counterexample. Use no generated expectation derived from the exact production result under test.

Adversarial matrix across all campaigns: (1) continuous/discrete ambiguity, units/shape and clock endpoint; (2) hidden feedthrough cycle and commit ordering; (3) ill-conditioned A, near-marginal poles and improper transfer; (4) nonfinite state and singular covariance; (5) PID saturation/reversal and incorrect derivative on reference; (6) infeasible QP and stale action; (7) malformed project, malicious NPZ, huge samples, Unicode paths and interrupted saves; (8) cancellation and late GUI results, missing encoder, absent peer/GPU; (9) stale artifacts, mismatched hashes, false readiness and benchmark semantics. At least one real counterexample must exercise each applicable class before release. If a repair changes numerical conventions, invalidate all dependent evidence and re-run oracle and end-to-end gates. Record cause, changed premise, earliest affected contract, commit and results; after three unchanged-cause unsuccessful repair cycles escalate with reproducer.

### 8.1 Proposed performance targets (not observations)

Reference qualification target: ordinary x86-64 4-core/8-thread laptop, 16 GB RAM, no GPU; specify exact CPU, OS, Python/BLAS, memory, power mode and thread count when measured. Also report lower-end 2-core/4 GB headless behavior with smaller sizes. No claim that all platforms meet reference targets. Use workload definitions below, deterministic parameters and warm/cold distinction. Targets may be re-baselined only with owner-approved ADR before comparison, not because a candidate is slow.

| Workload | Target on reference CPU | Measurement boundary |
|---|---|---|
| Scalar first-order closed loop, 100,000 ticks, 5 blocks | <=3 s, peak incremental RSS <=150 MB | compile and simulate separately, include result allocation |
| 12-state dense LTI, 10,000 ticks, 4 inputs/outputs | <=2 s | exact cached ZOH, include setup reported separately |
| 100-block sparse causal scalar diagram, 10,000 ticks | <=8 s | full scheduler and recorded probes; no omitted blocks |
| Bode 16-state SISO, 2,000 frequencies | <=1 s | complex solves, includes masking and result |
| 100 PID trials × 1,000 ticks | <=10 s | serial baseline, full metric calculation |
| UI 100k-point plot / 100-block diagram | >=20 fps during pan, p95 interaction latency <=100 ms | real display, decimation only for plot |
| 10 s 1080p/30 fps science MP4 | <=90 s | render + encoding + output verification |
| Linear MPC nx=4, nu=1, N=20 (H) | p95 <=25 ms per warm solve | same tolerances, verify residual; no real-time claim |
| Offline headless startup | <=2 s | fresh process and import, no network |

Benchmark harness writes JSON/CSV with workload/version, commit, settings, seeds, clock, dtype, solver tolerances, cache state, exact command, CPU/OS/BLAS versions, samples, p50/p95, min/max and RSS measurement method. Use at least 3 warmups and 10 measured repetitions for short tasks, 3 independent trials for long encodes and UI smoke, 100 solves for p95 MPC. Compare against identical semantics and baseline library where appropriate (python-control forced_response uses different interpolation if configured incorrectly; align ZOH first). Report raw samples, medians and bootstrap intervals for comparison where appropriate; no single fastest run. No CI timing gate on shared runners except gross runaway smoke; measure performance on described qualification machine and mark target UNVERIFIED if unavailable. Memory measurement includes native allocations through process RSS, not only tracemalloc. Track numerical error before speed and include setup/transfers for GPU. Do not claim SOTA, commercial readiness or hard real-time from this benchmark.

## 9. Installation, repository execution and CI

Python package built by setuptools or Hatchling, pyproject with explicit `requires-python >=3.11` and tested upper range in docs, pinned locks per supported OS/version. Extras `gui`, `dev`, `advanced-estimation`, `mpc`, `gpu` installed only as required; default desktop install includes gui and core. Use exact installed-version evidence rather than assuming latest releases work. Installer accepts `--offline <wheelhouse>` on Ubuntu and `-OfflineWheelhouse <path>` on Windows; use pip `--no-index --find-links` with complete lock and build dependency wheels, no network fallback. For connected installation user consents to package downloads; runtime must be offline. Wheelhouse creation script records file hashes and exact platform tags. FFmpeg install guide covers `winget`/manual official build and Ubuntu `apt` commands but does not execute elevated commands automatically. `doctor` checks ffmpeg/ffprobe and actual encoder. Qt offscreen tests use environment `QT_QPA_PLATFORM=offscreen`; Ubuntu real desktop may require xcb system libs documented separately. No system Python modification. Scripts fail nonzero with actionable errors, handle spaces and Unicode, and are idempotent for unchanged locks; never delete existing user projects. Store venv in `.venv` relative to script location and avoid relying on caller working directory.

Natural commands required:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
.\aether.ps1 doctor
.\aether.ps1 studio
.\aether.ps1 simulate examples/first_order_loop.json --out runs/first
```

```bash
bash ./install.sh
bash ./aether.sh doctor
bash ./aether.sh studio
bash ./aether.sh simulate examples/first_order_loop.json --out runs/first
```

CI scoped workflow on changes: ruff, selected pytest markers, headless installed-wheel smoke; use workflow dispatch inputs for campaign and full verification. Full gate F5 (and L5) on exact candidate head: Ubuntu 24.04 and Windows current supported runner, Python 3.11/3.12; core without optional backends, desktop Qt offscreen and FFmpeg decode lane, actual display smoke separately (Xvfb on Ubuntu is not a Windows desktop test), all oracle/property/integration/adversarial tests, package build, isolated installed-wheel run and offline wheelhouse run. For advanced include separate optional backend lanes and missing-dependency tests. GPU tests on suitable machine only; no GPU mandatory for release core, GPU claim remains unverified if unavailable. Pin actions to reviewed immutable SHAs; minimal permissions, no secrets exposed to untrusted PR, artifacts include logs, junit, run manifests and benchmark JSON when executed. Do not suppress failures or skip required tests to get green. CI runtime target under 15 minutes per ordinary lane (not guaranteed). Test suite collects actual tests and asserts expected coverage of campaign IDs; no `continue-on-error` for hard gates. Use full matrix once integrated, rerun affected tests during repair and full dependent gates after contract changes. Green CI at prior revision is not evidence for new head.

### 9.1 Sprint order and execution checkpoints

Day 1 first establish A and B numerical slice; C compiler and PID next; D design/estimation and examples after kernel gates. Day 2 assemble E studio and F exports/packaging. Parallelizable implementation surfaces are analysis and model/graph definitions after A, visual assets and docs after verified run interfaces; avoid concurrent edits to shared schema. Do not use the timetable as grounds to weaken acceptance. Preserve one stable vertical slice from A4 through D5 and F1 before expanding feature count. Full release target requires user-facing studio, not just CLI. Reserve full CI for final integration, scoped commands earlier. If time or runtime tools limit completion, hand off exact completed/open gate IDs, head SHA, test outputs, failing reproducer and next smallest valid packet. Never invent work performed. Branch naming proposal `feature/control-a-f`; commit messages `feat(control): B1 exact held-input propagation` etc; actual branch determined by repository inspection. Do not merge unrelated work, force-push or modify default branch without authorization.

## 10. Repository instruction files (copy verbatim into repository unless existing instructions require explicit reconciliation)

### AGENTS.md

```markdown
# AetherControl — Engineering Instructions

## Authority and scope
- Read this file, README, handoff, current git status/head, branch ancestry and CI before implementation. Preserve user changes and existing compatible functionality.
- The active user's explicit request controls scope. A–F initial release; G–L only when authorized. Never act on a physical device. No cloud, paid API, mandatory GPU or Blender. No automatic external upload.
- Work on scoped branch. Prepare commits/PR only with authority. No merge, release, force push, deletion or permission changes without explicit approval.

## Core-code-first
- Implement numerical contract and independent test first. Use NumPy/SciPy/python-control rather than rebuilding established algorithms; optional backends must not break CPU baseline.
- Maintain direction schema/models/numerics/analysis/simulation → application adapters. GUI is not a solver. No network or arbitrary code execution in project files.
- Validate units, shapes, domains, finite values, clock and resource bounds. Never implicitly transpose, round time, drop failed trials, insert delays, cancel unstable poles, or silently change precision/algorithm.
- One synchronous tick reads old state, computes instantaneous DAG, computes next state, commits atomically. Reject algebraic cycles. Exact LTI ZOH; nonlinear hold solver explicit tolerances. Outputs at t[k] before advance. No extra final update.
- PID, LQR, observer and Kalman follow handoff equations; distinguish controller design and implementation clocks. Treat solver errors, uncertain stability, infeasibility and missing measurements explicitly.

## Verification
- Maintain requirement and claim ledger keyed A1–L5 and R01–R12, evidence tied to exact revision and environment. States VERIFIED/PARTIAL/UNVERIFIED/FAILED/N/A; N/A needs rationale.
- Each packet: contract → implementation → scoped execution → independent oracle → adversarial falsification → repair/reverify → commit/checkpoint. No test deletion or threshold weakening for green status. Use analytic fixtures, alternate formulations, seeded properties and actual integration.
- Document root cause/reproducer and affected dependency gates; invalidate stale evidence. No placeholders, fabricated benchmarks, CI results or scientific claims. No untested portability claims. Separate planning from implementation and assurance from implementation evidence.
- Run ruff and relevant pytest during work; complete Windows/Ubuntu matrix at F5/L5, including installed package and exports, plus actual desktop smoke where possible. Record unavailable lanes explicitly.
- Benchmarks compare equal semantics, accuracy, input distributions and resource costs; raw samples, versions and commands retained. Performance target is not measured result.

## User experience and operations
- Every UI feature uses real SDK/kernel, synced recorded data and explicit units/timebase. Invalid or stale results marked. Keep UI responsive with bounded jobs, cancel safely, no worker widget access.
- Save atomically, version schemas, reject unsafe data. No pickle/eval/shell interpolation. Preserve originals on migration. Offline install options and license provenance required.
- Export actual SVG/PNG/CSV/NPZ/JSON/MP4 as applicable, validate decoded artifacts and manifest. Peer integration file-based and optional; distinguish protocol fixture from observed real peer run.

## Continuation and delivery
- Before stopping, record current branch/head, active/closed gates, requirements, tests and failures, assumptions, exact next step and authority boundary in docs/evidence/checkpoint.md. Reconcile ancestry and changed premises next session.
- Deliver complete files, tests, docs and runnable examples. No TODO-only feature implementations or UI mock as completion. Report residual limitations and decisions. No claim of v1.0 closure while hard gates remain unverified.
```

### CLAUDE.md

```markdown
# AetherControl — Session Continuation Contract

Read AGENTS.md as authoritative engineering constraints. Read the attached Master Implementation Handoff and current repository evidence, not just a previous summary. Check git status, branch/head, ancestry, open PRs and actual CI results before editing. The user controls scope; do not resurrect superseded tasks or expand beyond authorized campaigns.

At session start reconstruct the smallest next packet from docs/evidence/checkpoint.md, requirement ledger and observed tests. If files do not exist yet, begin A1. Compare exact revision and assumptions. Preserve unrelated work. For a divergent branch reconcile with the user-authorized target; do not assume the newest timestamp is correct.

Use UCS-Pro R7 contract/plan/spec/generate/integrate/verify/falsify/repair lifecycle; Trillion Developer++ as explicit specialist review, Algorithm Foundry for numerical contracts, OmO for dependency planning, Aether Synthesis for capability evidence, Adversarial Reviewer and Assurance Kernel for separate falsification and closure. Use available real tools; do not claim unavailable agents, parallel runtime, tests or CI. Trillion Protocol is reasoning-workflow intent, not new runtime capacity.

Prefer complete narrow changes over broad scaffolding. Implement mathematical kernel and tests before Qt, packaging or infrastructure. Reuse established libraries with locked versions and license notices. Preserve causal clock, dimensions, units, initial conditions, solver and sampling semantics. Never silently change scientific equations for a passing test.

For each A1–L5 packet write code, independent tests and evidence; execute scoped test commands, diagnose failures and re-run dependent gates. Reserve full matrix for integrated F5/L5, unless earlier platform-specific defect needs it. On failure record minimal reproducer and cause; repair earliest invalidated phase. Never repeat unchanged failed action. Use no placeholder implementation and no fabricated results.

Maintain branch-bound checkpoint: current SHA, predecessor, active requirements, completed gate references, failed tests, experiment lineage, rejected alternatives, dependency status, next packet and authority limits. A checkpoint is evidence, not permission. Do not merge or publish without explicit authorization. If no execution capability, mark UNVERIFIED and provide precise command for later execution rather than reporting PASS.

Keep responses compact: changes, exact verified evidence, blockers, decisions, next step. Do not paste the whole handoff back. Maintain README with actual supported commands, examples, diagrams, screenshots and scientific limitations. Preserve core-only offline support through all expansions.
```

## 11. Copy-ready execution prompts

### Initial implementation prompt — Campaigns A–F

```text
Execute the attached AetherControl Master Implementation Handoff end to end.

Activate Trillion Protocol.
Use UCS-Pro R7, Trillion Developer++, Algorithm Foundry, Cognitive Expansion Operator v2.0, OmO Controller, Aether Synthesis, Adversarial Reviewer, Assurance Kernel and any other relevant available skills.

Target repository: https://github.com/SaridakisStamatisChristos/AetherControl

Inspect the actual repository, current branch, CI, existing code and instructions. Read the attached specification in full. Implement Campaigns A–F, all subcampaigns A1–F5, in their specified dependency order.

Follow core-code-first development. Build a genuinely usable local-first, offline, CPU-capable control engineering studio for Windows and Ubuntu, with continuous/discrete state-space and transfer-function analysis, typed causal block diagrams, ZOH sampled-data simulation, PID and anti-windup, pole placement, LQR, observer and linear Kalman estimation, scientific experiments, graphical editing, synchronized plots and animations, CLI, SDK and real SVG/PNG/MP4/scientific exports.

Reuse mature libraries, preserve licenses and provenance. Preserve all scientific contracts, units, numerical accuracy, clock semantics, causality and reproducibility. No placeholders, superficial functionality, fabricated benchmarks, weakened gates, paid APIs, cloud, mandatory GPU or Blender. No hardware actuation.

Make autonomous engineering decisions within the handoff. Execute scoped verification during development and reserve the complete CI matrix for F5. Independently verify numerical behavior and falsify critical claims. Report any unverified gates honestly.

Prepare the implementation branch and pull request. Do not merge until authorized. Deliver a functional v1.0 candidate, install scripts, complete documentation, evidence ledger and reproducible commands. Preserve G–L for subsequent expansion.
```

### Subsequent expansion prompt — Campaigns G–L

```text
Continue AetherControl using the attached Master Implementation Handoff and the actual repository at https://github.com/SaridakisStamatisChristos/AetherControl.
Activate Trillion Protocol. Use UCS-Pro R7, Trillion Developer++, Algorithm Foundry, Cognitive Expansion Operator v2.0, OmO Controller, Aether Synthesis, Adversarial Reviewer, Assurance Kernel and other relevant skills.

Inspect branch/head, CI, evidence ledger and current implementation. Reconcile the A–F baseline and close any unresolved hard gates before proceeding. Implement G1–L5 in full, in dependency order: estimation and identification; optimal control and constrained MPC; multirate, hybrid and nonlinear control; robust control and assurance; ecosystem interoperability and scientific films; optimization, optional acceleration and advanced release. Preserve every original numerical and compatibility contract, including CPU-only operation. No placeholders or weakened tests; no actual hardware actuation. Verify every campaign with independent scientific oracles and adversarial tests, use scoped CI during development, full matrix at final L5. Record empirical evidence, limitations and exact revision. Prepare PR(s), no merge without authorization. If only a subset is authorized in the current request, execute that subset and hand off the next packet precisely.
```

## 12. Handoff assurance and open decisions

This document is a design artifact, not proof of a functioning repository. Numerical formulas are specified with independent acceptance oracles; all implementation gate states remain OPEN/UNVERIFIED until code execution. No CI run, real desktop smoke, peer integration, benchmark or GitHub mutation was performed in this conversation. The target repository was not inspected because this session is specification-only; implementation must inspect it. Library API references were checked against public documentation; exact locked versions and transitive licenses remain to be verified. The chosen native Qt architecture, single-rate causal initial graph, linear Kalman and LQR in v1, and MPC/multirate/nonlinear estimation in expansions are engineering decisions to balance depth and sprint realism. The separate OmO runtime was not exposed; planning is native role-separated analysis, not a claim of spawned independent workers. User's explicit hybrid workflow is respected at artifact boundaries; no plugin modification. No new memory storage requested.

Structural verification checks this document's 60 unique packet IDs, required fields and dependency order. A subsequent implementation session must treat any contradiction discovered in the specification as a contract issue: document the minimal correction, invalidate affected gates, and obtain owner approval for material deviations. Next action is to attach this Markdown and paste the initial prompt into the separate implementation session. Next Wave II specification after AetherControl is AetherSignal.