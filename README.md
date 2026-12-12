# QIDI Q2 — firmware audit and local fixes

**Target:** QIDI Q2 stock SoC firmware `01.01.03.04` (2026-11-23)  
**Status:** Work in progress, 2026-12-12

An independent technical investigation of the stock firmware on a QIDI Q2 with QIDI Box. The aim is to retain the original control stack and bootloaders while documenting reproducible defects and local improvements.

| Finding | Classification | Local status |
|---|---|---|
| [F01: LIS2DW sampling](docs/01-accelerometer.md) | Firmware defect | 389.08 → 1598.35 Hz; flash read-back verified |
| [F02: AI application](docs/02-algo-app.md) | Runtime failure / likely packaging defect | Service disabled; AI unavailable |
| [F03: Rockchip initialization](docs/03-rockchip.md) | Integration defect | Async/noatime verified after reboot |
| [F04: Adaptive mesh](docs/04-adaptive-mesh.md) | Efficiency improvement | 3×3 profiles verified on two objects |
| [F05: SAVE_CONFIG_QD](docs/05-save-config.md) | Status inconsistency exposed by F04 | Patch applied; next-print validation pending |
| [F06: Networking](docs/06-network.md) | Integration and local hardening | Partial validation |
| [F07: Host tuning](docs/07-host-tuning.md) | Optional local tuning | Boot and test prints successful |

The accelerometer measurement improved by a factor of 4.11, not a fourfold improvement in print quality. Surface finish appeared smoother to the operator; no controlled print-quality comparison was completed.

See [baseline](docs/baseline.md), [validation and recovery](docs/validation.md), [evidence](evidence/README.md), [references](docs/references.md) and [offline patch workflow](patches/README.md).

## Fix scripts

See [fix tools and configuration templates](patches/README.md) for the offline adaptive mesh and SAVE_CONFIG_QD patch generator, unit tests, AI service mitigation, Rockchip/root filesystem workaround, TCP ADB and remote-service controls, persistent Ethernet MAC and optional host drop-ins. No automatic MCU flashing or all-in-one installer is provided. The new wrappers are not yet printer-tested.

## Safety and scope

This is research documentation, not an installer or supported QIDI release. Results come from one printer unless otherwise stated. Back up files and relevant flash contents outside the printer. Preserve thermal protections, endstops and all safety limits. Do not modify a printing or heating machine. Do not rely on AI detection for safe operation. Power-loss recovery after the changes remains untested. No proprietary firmware images, full vendor sources or private device backups are distributed.

Independent project, not affiliated with QIDI. Contributions should include exact versions, reproduction steps and sanitized evidence. See [CONTRIBUTING.md](CONTRIBUTING.md) and [LICENSING.md](LICENSING.md).
