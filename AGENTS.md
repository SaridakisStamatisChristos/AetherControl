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
