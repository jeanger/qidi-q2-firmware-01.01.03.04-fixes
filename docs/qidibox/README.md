# QIDI Box — firmware internals and diagnostic notes

Independent static analysis and observations from a single QIDI Q2 with one QIDI Box. Investigated on 24 December 2026 on the 01.01.03.04 SoC package (see [test baseline](../baseline.md)). The printer is modified; stock-only reproduction and other firmware versions are untested.

This directory is for research, not installation instructions. No vendor binaries, decompiled source trees, private logs, device identifiers or recovery scripts are distributed here.

## Follow-up — 25 December 2026

[Updated research summary](../reverse-engineering/research-update-2026-12-25.md): offline tests clarify V1 status fields, F22 state handling, F19 candidates, startup buffer resets and material database handling. No new patch or validated recovery. The project still targets original QIDI firmware; Happy Hare and Bunny Box are comparison references only.

- [MCU firmware research](../mcu/README.md) — separate USB Box, RS485 Box and Buffer application analysis; the V1 USB Box leaves material-state decisions to the host.

[Fourth research pass](../reverse-engineering/phase4-patchability.md): tested extension feasibility, additional controller findings and the reported offline regression results. The [V1 state model](v1-state-model.md) separates startup input reports, API values and stored markers. No new installation is approved.

## Research checkpoint — 26 December 2026

[Consolidated findings and evidence levels](research-checkpoint-2026-12-26.md) — reported event-overlap research, native writer and RE-051 checkpoints, and failed device trial of a private RFID replacement prototype and verified original-module rollback. The prototype is withdrawn; no new patch is published.

## Reproducible offline host lab

- [Build the local ARM64 test environment](offline-test-environment.md) — Ubuntu/WSL, Debian 11, QEMU, isolated file-mode Klipper boot, local-only dictionary extraction and recorded native F12 checkpoints. Published host helper passed isolation and full file-mode baseline on the reference WSL/ARM64 lab; separate clean rebuild and public dictionary extractor on real images remain unverified. Vendor files, private fixtures and experimental extensions are not included.

## Technical research

- [Observable operation flows](operation-flows.md) — recorded native Load/Unload queues, completion and failure history.
- [Architecture and module dependencies](architecture.md) — V1/V2 adapter selection, all twelve Box modules and host-state relationships. Functional map, not an exhaustive call graph.
- [Host interfaces and state](../reverse-engineering/interfaces.md) — named object references, operation/status boundaries and persistence.
- [Buffer control](buffer-control.md) — new static candidates for F19; no validated repair.
- [Community projects](community-projects.md) — open alternatives and comparison material.
- [Shared-object inventory and methodology](../reverse-engineering/README.md) — broader Klipper-fork research and evidence levels.

The [broader research register](../reverse-engineering/findings.md) records RE-002–007 and the remaining firmware findings. The earlier report supports a stale-marker mechanism and variant-specific feed-monitoring differences. The later report narrows the original incidents; their physical root causes remain open.

## Investigations

- [RE-051 — Auto-Reload/tool-change shutdown](re051-auto-reload-tool-change.md): operator-run original-module offline reproduction, isolated experimental correction, control comparisons, restart/removal evidence and limited device startup/activation; no physical defect-correction validation or public patch.
- [F22 — unload failure, persistent slot state and invalid stepper lookup](f22-unload-state-machine.md): reproduced incident and binary-confirmed validation defect; safe recovery remains unverified.
- [F22 — incident history and withdrawn reset](../22-box-unload-recovery.md): original observations and read-only diagnosis.
- [F22 — hub-sensor diagnostics](f22-hub-sensor-diagnostics.md): physical-path observations, MCU startup input evidence, corrected inlet-transition interpretation and leading sensor/input-path hypothesis; manufacturer-assisted diagnosis pending.
- [F19 — buffer and filament synchronization](../19-box-sync.md): separate unresolved feed-loss investigation.
- [F17 — Fluidd Box integration](../../patches/fluidd/README.md): separate UI add-on.
- [F12 — saved-variable persistence](../../patches/variables/README.md): atomic Python writes, native Box writer coverage incomplete.
- [Persistence and concurrency](persistence-and-concurrency.md): native writer inspection, actual reader tests, modeled lost updates and task-state investigation; no association with the original F22 hub input established.

Follow [AGENTS.md](../../AGENTS.md) for all device work. Preserve sensors and thermal protections. Do not edit saved slot variables based on this research, deliberately reproduce failed unloading or install a speculative reset macro.
