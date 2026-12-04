<p align="center"><img src="docs/assets/banner.svg" alt="AetherControl — scientific control engineering workstation" width="100%"></p>

<p align="center">
  <a href="https://github.com/SaridakisStamatisChristos/AetherControl/actions/workflows/qualification.yml"><img alt="Qualification workflow" src="https://github.com/SaridakisStamatisChristos/AetherControl/actions/workflows/qualification.yml/badge.svg"></a>
  <img alt="Release candidate" src="https://img.shields.io/badge/version-1.0.0rc1-287d93">
  <img alt="Python 3.11 and 3.12" src="https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776ab">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-35a36b"></a>
  <img alt="CPU and offline" src="https://img.shields.io/badge/runtime-CPU%20%2F%20offline-526780">
</p>

**AetherControl** is a local-first scientific workstation for modeling, simulating, analyzing and designing feedback control systems. Edit causal diagrams, inspect numerical models, run repeatable experiments and export scientific figures or recorded animations. No account, paid API, GPU or cloud service is needed at runtime.

**Status:** v1.0.0rc1 — automated qualification passed at [7ab10ea](https://github.com/SaridakisStamatisChristos/AetherControl/commit/7ab10ea66b67f33bf06d2fe40a0a18161b19a247). This is a research and educational simulation tool, not a certified industrial controller or real-time actuator interface.

## Capabilities

| Domain | Implemented capabilities |
|---|---|
| Linear systems | Continuous/discrete state space, proper SISO transfer functions, exact ZOH and bilinear discretization |
| Analysis | Step, impulse, initial and forced response; frequency response, Bode, poles, zeros, ranks, PBH, root locus, finite-grid margins |
| Causal graphs | Typed scalar/vector ports, explicit units, sums, gains, delays, integrators, algebraic-loop rejection |
| Controller design | PID, filtered derivative, saturation, anti-windup, bounded grid tuning, pole placement, continuous/discrete LQR |
| Estimation | Discrete observer, normalized D=0 Kalman graph, process noise, missing measurements, innovation and NIS |
| Physical experiments | Mass-spring-damper, DC motor, RLC, thermal/tank examples, nonlinear pendulum and unicycle |
| Desktop | Native Qt diagram editor, matrices, parameter inspector, undo/redo, run comparison, synchronized traces and playback |
| Reproducibility | Seeded streams, revision-linked runs, partial-run diagnostics, validated project JSON |
| Output | CSV, NPZ, JSON, SVG, PNG, MP4; versioned exchange envelopes, command line and Python SDK |

## From model to experiment

![Causal feedback example](docs/assets/feedback-loop.svg)

Load **first_order_loop**, change the gain in the inspector, and run again. Compare matching runs, inspect exact recorded samples or export a figure. The graph above is a conceptual diagram; the response below is calculated from the independent sample-before-update recurrence, not a fabricated screenshot or benchmark.

![Analytical first-order feedback response](docs/assets/feedback-response.svg)

For the example, the held-input recurrence has equilibrium 2/3 with a 10 ms sample period. The numeric result retains the final sample; video frames use the declared playback clock.

## Architecture

![Architecture](docs/assets/architecture.svg)

The numerical kernel is independent of the desktop. Native Qt/QPainter traces cache static rendering and preserve time-pixel extrema, with synchronized zoom and pan, exact cursor inspection and uncertainty bands. Matplotlib supplies scientific analysis figures and recorded-state physical scenes; FFmpeg encodes video on the CPU.

## Quick start

Requirements: Python 3.11 or 3.12, Windows or Ubuntu. FFmpeg and ffprobe are required for MP4. Linux desktop installations may need Qt system libraries. Initial dependency acquisition requires internet unless using a prepared wheelhouse.

### Ubuntu

```bash
git clone https://github.com/SaridakisStamatisChristos/AetherControl.git
cd AetherControl
bash install.sh
bash aether.sh doctor
bash aether.sh studio
```

### Windows (PowerShell)

```powershell
git clone https://github.com/SaridakisStamatisChristos/AetherControl.git
cd AetherControl
powershell -ExecutionPolicy Bypass -File .\install.ps1
.\aether.ps1 doctor
.\aether.ps1 studio
```

### Headless experiments

```bash
aethercontrol examples list
aethercontrol validate examples/first_order_loop.json --json
aethercontrol simulate examples/first_order_loop.json --out runs/first
aethercontrol analyze examples/first_order_loop.json --model plant --kind bode --out bode.json
aethercontrol export runs/first --format svg,png,csv,mp4 --out exports/first
```

Use the launchers above if the virtual environment is not activated. Output directories must be new.

### Python SDK

```python
import numpy as np
from aethercontrol import StateSpace, analyze, simulate, export_run
from aethercontrol.experiments import example

plant = StateSpace([[-1]], [[1]], [[1]], [[0]])
response = analyze(plant, {"kind": "step", "time_s": np.arange(101)*.01})
run = simulate(example("first_order_loop"))
assert run.complete
export_run(run, "first-run", ("npz", "csv", "svg", "png"))
```

### Fully offline installation

On a connected machine with matching OS, architecture and Python minor version:

```bash
python scripts/prepare_wheelhouse.py --out wheelhouse
```

Copy the repository and entire wheelhouse to the offline machine. Use `bash install.sh --offline wheelhouse` on Ubuntu or `powershell -ExecutionPolicy Bypass -File .\install.ps1 -OfflineWheelhouse wheelhouse` on Windows. The installer checks wheelhouse hashes. Install system Qt libraries and FFmpeg separately if needed.

For a headless installation without the desktop dependencies, install the candidate wheel with `pip install aethercontrol==1.0.0rc1 --no-index --find-links wheelhouse --constraint wheelhouse/requirements.txt` into a fresh environment.

## Experiment gallery

| Collection | Included projects |
|---|---|
| Feedback and dynamics | first_order_loop, first_order_fast, second_order_damping, sampled_delay, pid_saturation |
| Physical systems | rlc, motor_speed_normalized, spring_position, pendulum_swing_down, unicycle_path, thermal_normalized, tank_normalized |
| State estimation and design | lqr_double_integrator, observer_estimate, noisy_kalman |

Each of the fifteen templates has passed execution and parameter-edit tests. See [experiment notes](docs/EXPERIMENTS.md) for invariant descriptions.

## Verified release evidence

| Platform | Python | Tests at qualified head |
|---|---|---:|
| Ubuntu 24.04 | 3.11 | 128 passed |
| Ubuntu 24.04 | 3.12 | 128 passed |
| Windows runner | 3.11 | 128 passed |
| Windows runner | 3.12 | 128 passed |

[Full qualification run](https://github.com/SaridakisStamatisChristos/AetherControl/actions/runs/47345527351) · [Scoped run](https://github.com/SaridakisStamatisChristos/AetherControl/actions/runs/47345527247). All four lanes passed isolated core-only offline installation, installed-wheel socket-guard smoke, lint, GUI and real media tests. The required twenty-cycle worker cancellation test passed. The qualification run artifacts contain actual offscreen screenshots, JUnit reports and installed dependency/license inventories.

The graphical assets above are original explanatory SVG diagrams and an analytical reference plot, not screenshots. No performance numbers are claimed. Physical desktop inspection, reference-machine benchmarks, and real sibling application interoperability remain unverified. The [checkpoint](docs/evidence/checkpoint.md) and [original handoff](docs/AetherControl-Master-Implementation-Handoff.md) distinguish automated evidence from remaining specification obligations.

## Project structure

```text
src/aethercontrol/    numerical models, analysis, graph, controllers, UI, SDK
examples/             editable scientific experiments
schemas/              project schema
tests/                numerical, adversarial, desktop and media tests
scripts/              offline wheelhouse, smoke, benchmark and license tools
requirements/         platform/Python dependency locks
docs/                 guides, graphics, evidence and original handoff
.github/workflows/     scoped and full cross-platform qualification
```

## Scientific boundaries and future development

Single-rate graphs, explicit clocks and units, sample-before-update semantics. Finite-grid margins are not global stability certificates. Kalman graph estimation is normalized and discrete with zero feedthrough. Simulations do not establish hardware safety. Campaigns G–L remain reserved for future development.

Read the [getting started guide](docs/GETTING_STARTED.md), [benchmark methodology](docs/BENCHMARKS.md), and [qualification ledger](docs/evidence/ledger.json).

## License

Original code and documentation: [MIT](LICENSE). Dependencies retain their original licenses; see [third-party notices](THIRD_PARTY_NOTICES.md). FFmpeg is an external executable whose redistribution terms depend on its actual build.

---

*Part of the Aether scientific software ecosystem.*
