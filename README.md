# QIDI Q2 — firmware audit and local fixes

📖 **Read the full story**

- 🇬🇧 [English – Inside the QIDI Q2 Firmware](Description.md)
- 🇩🇪 [Deutsch – QIDI Q2 im Firmware-Check](Beschreibung.md)

Independent technical investigation of the QIDI Q2 stock firmware. The project documents observed defects, upstream fixes, local workarounds and measured results without replacing the original printer control stack.

**Tested device:** one QIDI Q2 with QIDI Box, SoC package `QD_Q2_SOC_01.01.03.04_20261123_Release_NA`, investigated 11–12 December 2026 with follow-up tests on 17–18 December. Other firmware versions and package variants are outside the current validation scope.

**Status: research and experimental fixes, not a production-ready firmware distribution.** The manually performed changes and the newly packaged tools have different validation levels.

## QIDI Box in Fluidd (F17)

![QIDI Box card showing four filament slots, RFID, Load/Unload, material editing and successful operation status](patches/fluidd/box-card-0.5.2.webp)

Live view of the experimental F17 v0.5.2 add-on on the tested Q2. [Implementation, full dashboard screenshot and installation notes](patches/fluidd/README.md).

| Finding | Classification | Evidence and limitations |
|---|---|---|
| [F01: LIS2DW sampling](docs/01-accelerometer.md) | Firmware defect | 389.08 → 1598.35 Hz; recorded flash read-back verification |
| [F02: AI application](docs/02-algo-app.md) | Startup failure; packaging defect reported independently | Service disabled on test printer, not repaired |
| [F03: Rockchip initialization](docs/03-rockchip.md) | Integration defect and optional workaround | Async/noatime verified after reboot; power-loss recovery untested |
| [F04: Adaptive mesh](docs/04-adaptive-mesh.md) | Experimental change | 3×3 profiles on two objects; purge geometry must be checked |
| [F05: SAVE_CONFIG_QD](docs/05-save-config.md) | Status inconsistency after F04 | Offline tests passed; live post-patch print verification pending |
| [F06: Networking](docs/06-network.md) | Integration and local hardening | Partial validation; wired Ethernet and USB ADB untested |
| [F07: Host tuning](docs/07-host-tuning.md) | Optional resource management | Boot and test prints successful; no controlled performance benchmark |
| [F08: M204](docs/08-m204.md) | Macro defect and optional acceleration trial | Console tests passed at 20000 and 6000 mm/s². Later cube looked worse; cause unresolved. Controlled comparison pending. |
| [F09: Electronics monitoring](docs/09-electronics.md) | Optional sensors and a startup failure | Host and THR readings verified. Mainboard MCU sensor halted Klipper and was rolled back. |
| [F10: Box settings](patches/box/README.md#f10) | Fluidd input validation | 40 °C accepted on one Box. Operator confirmed zero. Pair with F11. |
| [F11: Box target limits](patches/box/README.md#f11) | Server-side validation defect | Paired patch installed. Boundary checks tested offline only. |
| [F12: Saved variables](patches/variables/README.md) | In-place writes can lose settings | Atomic replacement tested on one Q2. Power loss and long-term behaviour untested. |
| [F13: Probe retries](patches/probe/README.md) | Retry counter reset and re-zero order | Ten offline tests; normal homing and probing verified on one Q2. Retry path and full mesh not tested on hardware. |
| [F15: Temporary Z offsets](patches/z-offset/README.md) | Temporary zero can overwrite saved offset | 14 offline tests; zero-offset validity and state restore checked on one Q2. Actual early cancellation with a nonzero saved offset untested. |
| [F17: Fluidd Box integration](patches/fluidd/README.md) | Separate experimental UI add-on | Native card, RFID, catalog editor and Load/Unload tested on one Q2; v0.5.2 fixes partial Vuex task handling. External spool write and persistence unverified. |

**Optional localization (L):** [L01 / L02 — English console and log messages](patches/localization/README.md). Startup and selected translated messages verified on one Q2 with F13/F15; L02 requires the exact F13 probe baseline. No complete translation or full post-patch print validation.

[18 December recalibration and comparison](evidence/recalibration/README.md): corrected sample rate remains ~1598 Hz; repeated X peak at 51.5 Hz, Y peak at 49.9 Hz. Machine-specific MZV trial persisted after restart. Subjective cube differences remained marginal.

The measured accelerometer sample rate improved by a factor of 4.11. This is not a quantitative measure of print-quality improvement. The operator reported smoother prints, but no controlled print-quality comparison was performed.

## Principal firmware fix: toolhead LIS2DW

The most significant measured correction is the toolhead MCU FIFO fix, not the host tuning. See the [recorded toolhead flash and verification procedure](patches/toolhead/README.md), including exact binary and tool hashes, upstream attribution and recovery limitations. The [original CSV captures and analysis](evidence/accelerometer/README.md) independently reproduce the measured rate improvement.

## AI-assisted maintenance (ChatGPT, Claude and other assistants)

Not comfortable working through the technical documents alone? Use the repository with an AI assistant as an interactive maintenance guide. Start with [AGENTS.md](AGENTS.md), which defines a read-only audit, compatibility gates, separate operator approvals, backup and rollback checks, and stricter MCU safety requirements.

Provide the repository URL and explicitly ask your assistant to read AGENTS.md. If it cannot retrieve the files, attach the repository archive or relevant documents instead. A link alone does not grant access to your printer, and not every chat assistant automatically loads AGENTS.md.

Suggested prompt:

> Read AGENTS.md in this repository and use the referenced documentation to guide me through a read-only audit of my QIDI Q2. Work interactively, one step at a time, in my language. Verify my actual hardware and firmware before proposing fixes. Wait for my command output and explicit approval before each change. Do not assume that the documented test device matches mine.

The assistant should help you understand and verify each step, not run an unattended installer. You remain in control of the printer. AI guidance cannot certify a hardware modification or guarantee recovery.

## Start here

- [Test baseline](docs/baseline.md) — firmware, hardware and scope.
- [Fix tools and configuration templates](patches/README.md) — preview-first, separately selected helpers with rollback guidance.
- [Local Klipper includes](patches/klipper/README.md) — select the M204 fix, electronics sensors or optional lower acceleration separately.
- [Filesystem and network workarounds](patches/host/network-filesystem.md) — specific installation considerations.
- [Validation and recovery](docs/validation.md) and [technical review](docs/review.md) — completed checks and remaining work.
- [Evidence](evidence/README.md) and [references](docs/references.md) — recorded measurements, anonymized excerpts and community attribution.

Run offline checks from the repository root:

```sh
bash tools/check_repo.sh
```

The Python checks are fixture-based. They do not operate a physical printer or certify its safety.

## Safety and scope

No automatic MCU flashing or all-in-one installer is provided. Review the code locally, verify the installed firmware independently, make off-device backups and ensure a working recovery path. Never make changes while the machine is heating, moving or printing. The preflight check is a status snapshot, not an interlock. Preserve all thermal protections and endstops. Never raise motion limits. The optional F08 reduction requires a separate decision. Never rely on AI detection for safe operation.

Keep the vendor mesh procedure unless the complete print and purge paths are compatible with adaptive meshing. Power-loss recovery after the filesystem changes and a full eMMC restore remain untested. The tools may affect cloud access, support and recording features; do not assume disabling selected services guarantees network isolation.

This project is independent and not affiliated with QIDI. Do not publish proprietary firmware images, complete vendor source trees, credentials or private device backups. Contributions should include exact versions, reproduction steps and sanitized evidence. See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md) and [LICENSING.md](LICENSING.md).
