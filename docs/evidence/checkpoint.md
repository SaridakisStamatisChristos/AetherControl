# AetherControl release checkpoint

**v1.0.0rc1 — automated-qualified candidate; owner authorized regular merge.** Original A–F specification remains more extensive than the automated gate. No full v1.0 acceptance or hardware certification is asserted.

## Observed exact functional revision

`7ab10ea66b67f33bf06d2fe40a0a18161b19a247`: [full qualification](https://github.com/SaridakisStamatisChristos/AetherControl/actions/runs/47345527351), [scoped checks](https://github.com/SaridakisStamatisChristos/AetherControl/actions/runs/47345527247).

| Lane | Result |
|---|---|
| Ubuntu 24.04 / Python 3.11 | 128 passed, 15 warnings |
| Ubuntu 24.04 / Python 3.12 | 128 passed, 15 warnings |
| Windows / Python 3.11 | 128 passed, 15 warnings |
| Windows / Python 3.12 | 128 passed, 15 warnings |
| Scoped headless | 124 passed |
| Scoped desktop/media | 4 passed |

All four full lanes passed core-only offline wheel installation, socket-guard smoke, lint, desktop and media tests. Twenty-cycle cancellation and 250 ms budget passed. Qualification artifacts contain reports, wheelhouse manifests, screenshots and dependency inventories.

Earlier failures and repairs remain in Git history, [R7 closure](R7-CLOSURE.md) and [GUI repair](R7-GUI-REPAIR.md). The native QWidget renderer replaced the affected PyQtGraph painting path.

## Remaining obligations

See the [packet ledger](ledger.json) for conservative 30-packet dispositions. Physical desktop inspection, reference-machine benchmarks and real sibling runtime interoperability are unverified. Broader handoff adversaries and acceptance requirements not evidenced by the tests are not silently waived. G–L remain reserved. No measured performance claims.

The consolidation changes documentation and original-code licensing only; application source and test gates are retained. The owner delegated license selection and authorized a regular merge preserving the full history. MIT was selected; third-party license terms remain unchanged.
