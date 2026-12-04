# AetherControl release checkpoint

Status: **v1.0.0rc1, PARTIAL; not approved for merge or release.**

The repository began empty. A minimal main baseline permits the isolated implementation PR; all application changes are on `feature/a-f-control-studio`. Original A1–F5 gates and reserved G–L specification are preserved verbatim in the handoff. No gate was weakened.

## Observed qualification

- Revision `0c008b7`, run [47333174520](https://github.com/SaridakisStamatisChristos/AetherControl/actions/runs/47333174520): both Ubuntu lanes passed 74 tests; Windows smoke failed because the temporary directory was its own cwd.
- Revision `54892d6`, run [47333827260](https://github.com/SaridakisStamatisChristos/AetherControl/actions/runs/47333827260): both Ubuntu lanes passed 77 tests; both Windows lanes passed the offline smoke and 76 tests, with one failure in independent MP4 decoding because the installed FFmpeg rejected the legacy `-vsync` option. No production encode failure was observed.
- Revision `701b9eb`: replacement `-fps_mode passthrough` retains frame comparison; public analysis dispatcher, gallery mutation tests, deterministic prefix tests, and CLI equivalence added. [Qualification run 47334336591](https://github.com/SaridakisStamatisChristos/AetherControl/actions/runs/47334336591) and [scoped run 47334336549](https://github.com/SaridakisStamatisChristos/AetherControl/actions/runs/47334336549) must be inspected; this document does not assert an unobserved outcome.

## Remaining gate obligations

- **A1 — Repository/platform:** Explicit core-only missing-Qt installed-wheel and typing evidence.
- **A2 — Schema/persistence:** Broader property and compressed-payload adversaries.
- **A3 — Models:** Remaining hand-calculated derivative and pathological normalization cases.
- **A4 — Timebase:** Full overflow and allocation adversaries; latest tests not yet observed.
- **A5 — Oracles:** Full fixture-to-requirement trace and comprehensive clock mutation evidence.
- **B1 — Held-input LTI:** Extreme-step and nonfinite exponential adversaries.
- **B2 — Responses:** Complete MIMO/arbitrary-held-input and nonuniform-clock gate.
- **B3 — Frequency:** All MIMO/negative-gain/zero/Nyquist oracle and plot agreement cases.
- **B4 — Stability/ranks:** Hidden-unstable, near-defective, PBH and complete classification fixtures.
- **B5 — Interconnections:** Series/parallel public interface and multi-crossing/cancellation adversaries.
- **C1 — Typed registry:** Complete vector signed-sum/fan-out and registry mutation tests.
- **C2 — Causality:** Explicit delayed-loop and two-integrator cascade oracle.
- **C3 — Network simulation:** Mutation during run, nonfinite-prefix and all clock adversaries.
- **C4 — PID:** Full final-tick and initial derivative/measurement parameter coverage.
- **C5 — Tuning:** Complete invalid trials, metric oracle and sweep provenance cases.
- **D1 — Control design:** All infeasible/ill-conditioned and target-pole fixture gates.
- **D2 — Observer:** Independent augmented observer-feedback recurrence and unobservable adversaries.
- **D3 — Kalman:** Graph process noise/missing measurement support and dimensional covariance scope.
- **D4 — Physical library:** Remaining straight path and invalid physical parameter oracles.
- **D5 — Gallery:** Latest per-template tests and documentation of all independent invariants.
- **E1 — Workspace:** Manual display smoke, cancellation dialogs, saved screenshot artifacts.
- **E2 — Canvas:** Full GUI wiring, overlap/delete, keyboard and layout-only invariance tests.
- **E3 — Plots:** Covariance uncertainty band, complete min/max decimation and linked-axis gates.
- **E4 — Animation:** Full camera/interpolation/scale/angle adversarial matrix.
- **E5 — Worker:** 250 ms cancellation, 20 lifecycle iterations and actual desktop responsiveness.
- **F1 — SDK/CLI:** Full diagnostics/exit codes, optional GUI isolation and latest exact-head tests.
- **F2 — Exports:** Windows independent frame-decode repair pending; full cancellation/encoder/path adversaries.
- **F3 — Exchange:** All five peer fixtures; actual sibling interoperability UNVERIFIED.
- **F4 — Install:** Repeated/read-only/missing dependency install tests and manual desktop launch.
- **F5 — Release:** Exact final matrix, manual desktop, complete ledger/gates, benchmark qualification and owner license authorization.

The independent execution evidence is remote GitHub Actions, not a local manual desktop or a separately spawned agent. All 30 packet states are deliberately conservative. Passing a subset is not proof of the complete hard gate. Cross-repository peer testing, physical desktop smoke, reference-machine benchmarks, and final owner-selected repository license remain unverified. No benchmark or performance claims.
