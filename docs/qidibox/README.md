# QIDI Box — firmware internals and diagnostic notes

Independent static analysis and observations from a single QIDI Q2 with one QIDI Box. Investigated on 24 December 2026 on the 01.01.03.04 SoC package (see [test baseline](../baseline.md)). The printer is modified; stock-only reproduction and other firmware versions are untested.

This directory is for research, not installation instructions. No vendor binaries, decompiled source trees, private logs, device identifiers or recovery scripts are distributed here.

## Technical research

- [Observable operation flows](operation-flows.md) — recorded native Load/Unload queues, completion and failure history.
- [Architecture and module map](architecture.md) — scope and targets, not a verified call graph.
- [Buffer control](buffer-control.md) — new static candidates for F19; no validated repair.
- [Community projects](community-projects.md) — open alternatives and comparison material.
- [Shared-object inventory and methodology](../reverse-engineering/README.md) — broader Klipper-fork research and evidence levels.

The [broader research register](../reverse-engineering/findings.md) records RE-002–007 and the remaining firmware findings. The new report supports a stale-marker mechanism and variant-specific feed-monitoring differences; causation for the original incidents remains open.

## Investigations

- [F22 — unload failure, persistent slot state and invalid stepper lookup](f22-unload-state-machine.md): reproduced incident and binary-confirmed validation defect; safe recovery remains unverified.
- [F22 — incident history and withdrawn reset](../22-box-unload-recovery.md): original observations and read-only diagnosis.
- [F19 — buffer and filament synchronization](../19-box-sync.md): separate unresolved feed-loss investigation.
- [F17 — Fluidd Box integration](../../patches/fluidd/README.md): separate UI add-on.
- [F12 — saved-variable persistence](../../patches/variables/README.md): separate persistence patch; interaction with F22 has not been ruled out.

Follow [AGENTS.md](../../AGENTS.md) for all device work. Preserve sensors and thermal protections. Do not edit saved slot variables based on this research, deliberately reproduce failed unloading or install a speculative reset macro.
