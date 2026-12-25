# QIDI Q2 — firmware reverse-engineering research

This is a documentation-only research area for the Klipper fork shipped on the QIDI Q2. It extends beyond the QIDI Box and is separate from the repository's tested or experimental patch procedures.

## Scope

The initial inventory was captured on 24 December 2026 on the single modified Q2 described in the [test baseline](../baseline.md), SoC package 01.01.03.04. It is not a stock-only comparison, and no other firmware versions or hardware variants are covered by this capture.

- [Module inventory and roles](module-inventory.md) — all 23 shared objects, process mappings and later research coverage.
- [Stock firmware system architecture](system-architecture.md) — host, native extensions, mainboard, toolhead and Box MCU boundaries.
- [Host interfaces and state](interfaces.md) — object dependencies, native operations, status, events and persistence.
- [Methodology and evidence levels](methodology.md) — static inspection, reported offline execution, differential tests and reconstruction limits.
- [QIDI Box research](../qidibox/README.md) — architecture, community projects and the open F19/F22 investigations.
- [MCU firmware research](../mcu/README.md) — five application images, MCU-side architecture, host boundary and separate emulation evidence.

See the [research guide and F19/F22 cross-reference](../../README.md#research-guide) for how printer findings, host entries and MCU reports relate.

## Updated research (25 December 2026)

- [Research update](research-update-2026-12-25.md) — reported offline execution and historical device-data analysis; revised interpretation of F19/F22, additional Box findings and limitations. The third pass recorded 44 host entries. The fourth pass below brings the total to 49. Safety-sensitive details remain private. The corrected F22 interpretation withdraws the earlier spool-end inference. See also the [extended MCU report](../mcu/extended-emulation-2026-12-25.md), a separate 38-entry research register with 209 reported emulator tests.

- [Fourth research pass — extension feasibility and regression testing](phase4-patchability.md) — 49-entry private register, five additional findings, V1 state model, and reported offline patch-candidate tests. No deployable patch.

- [Persistence and concurrency follow-up](../qidibox/persistence-and-concurrency.md) — additional evidence about F12 bypass paths and modeled lost updates; existing research counts unchanged.

## Earlier research pass (24 December 2026)

- [Upstream comparison](../upstream-comparison/README.md) — reported best matching Klipper revision and file-count breakdown.
- [Findings register](findings.md) — the initial 26 entries, evidence categories and limitations.
- [Motion control](../motion-control/README.md) — motion and print-feature candidates.
- [Safety: hotend fan](../safety/hotend-fan-monitoring.md) and [heater verification](../safety/heater-verification.md) — pending configuration review and private reporting.
- [Box buffer and unload](../qidibox/README.md) — updated F19/F22 assessment.

The analysis remains incomplete; the reference baseline is strongly supported, not independently established by a full history comparison. The MCU source was absent from the capture. Most non-Box binaries have only initial static coverage. No new tests on the printer. The latest private drafts remain unapproved and unpublished as executable changes.

No vendor binaries, reconstructed source trees, private backups, raw device logs or device identifiers are distributed. Research notes are not installation or recovery instructions. No new patch accompanies this inventory. Follow [AGENTS.md](../../AGENTS.md), [SECURITY.md](../../SECURITY.md) and [LICENSING.md](../../LICENSING.md).
