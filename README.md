# AetherControl

A local, CPU-only scientific control laboratory. **Development candidate — not a qualified v1.0 release.** No hardware or real-time control interface.

```mermaid
flowchart LR
  JSON[Editable project] --> V[Validated graph]
  V --> K[Sampled numerical kernel]
  K --> R[Recorded arrays]
  R --> S[Qt studio]
  R --> E[CSV / NPZ / SVG / PNG / MP4]
```

## Install and run

Python 3.11 or 3.12. Internet is needed for initial package downloads unless a complete offline wheelhouse is provided. Runtime has no service dependency.

Ubuntu:
```bash
bash install.sh
bash aether.sh doctor
bash aether.sh studio
bash aether.sh simulate examples/first_order_loop.json --out runs/first
bash aether.sh export runs/first --format svg,png,csv,mp4 --out exports/first
```
Windows:
```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
.\aether.ps1 doctor
.\aether.ps1 studio
.\aether.ps1 simulate examples/first_order_loop.json --out runs/first
```

MP4 requires a separately installed ffmpeg and ffprobe (Ubuntu: apt package ffmpeg; Windows: official build or winget). Qt may require system desktop libraries on Ubuntu. No installer elevates privileges.

## Current functionality
Explicit continuous and discrete LTI models, SISO transfer functions, augmented-exponential ZOH, sample-before-update timing, typed single-rate graphs, algebraic loop rejection, PID with filtered derivative and anti-windup, state feedback, discrete observer and Kalman estimation, nonlinear held-input pendulum/unicycle, editable gallery, JSON editor and trace cursor. Headless analysis and design commands, recorded CSV/NPZ/JSON and figure/video output. Video currently animates the recorded trace cursor, not the physical scene.

```bash
aethercontrol examples list
aethercontrol validate examples/first_order_loop.json --json
aethercontrol analyze examples/first_order_loop.json --model plant --kind bode --out bode.json
aethercontrol design examples/first_order_loop.json --model plant --method lqr --config design.json --out result.json
```

LQR configuration example: `{"Q":[[1]],"R":[[1]]}`. The example plant is scalar. Closed-loop sampled feedback is not identical to continuous feedback. All simulation results are educational/engineering exploration only, not hardware safety certification.

## Qualification
See [evidence ledger](docs/evidence/ledger.json) and [checkpoint](docs/evidence/checkpoint.md). Full A–F acceptance remains open. G–L are not implemented. Direct dependencies are pinned; complete platform-specific transitive locks and license inventories remain open. No repository license has been assigned pending owner authorization.
