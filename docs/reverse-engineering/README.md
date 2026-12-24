# QIDI Q2 — firmware reverse-engineering research

This is a documentation-only research area for the Klipper fork shipped on the QIDI Q2. It extends beyond the QIDI Box and is separate from the repository's tested or experimental patch procedures.

## Scope

The initial inventory was captured on 24 December 2026 on the single modified Q2 described in the [test baseline](../baseline.md), SoC package 01.01.03.04. It is not a stock-only comparison, and no other firmware versions or hardware variants are covered by this capture.

- [Module inventory](module-inventory.md) — files present and process mappings observed.
- [Methodology and evidence levels](methodology.md) — static analysis, reconstruction limits and verification steps.
- [QIDI Box research](../qidibox/README.md) — architecture, community projects and the open F19/F22 investigations.

Future work includes comparison with the appropriate upstream Klipper revision, motion and sensor interfaces, thermal management and the dependencies between host and MCU firmware. Exact source ancestry and the semantics of many vendor modules remain unverified.

No vendor binaries, reconstructed source trees, private backups, raw device logs or device identifiers are distributed. Research notes are not installation or recovery instructions. No new patch accompanies this inventory. Follow [AGENTS.md](../../AGENTS.md), [SECURITY.md](../../SECURITY.md) and [LICENSING.md](../../LICENSING.md).
