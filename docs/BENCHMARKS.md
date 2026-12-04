# Qualification workloads

The handoff specifies targets on an ordinary 4-core/8-thread x86-64 laptop, 16 GB RAM. Shared GitHub runners are not the reference machine. No performance target is claimed.

Run one workload per fresh process after installation, setting BLAS threads explicitly, for example:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python scripts/benchmark.py --workload scalar --out bench-scalar --reference-description "CPU, RAM, OS, power mode"
```

Available workloads: scalar, dense, sparse, bode, pid, video, startup. Video uses a real 1080p 30 fps CPU encode. The harness records raw samples, percentiles, warmup count, host metadata and setup duration. Linux RSS is process high-water mark, not incremental RSS; measure incremental RSS and Windows native memory separately. UI pan and latency require a real desktop, not the offscreen Qt test. Benchmark claims stay UNVERIFIED until these physical-machine measurements and numerical-oracle comparisons are available.