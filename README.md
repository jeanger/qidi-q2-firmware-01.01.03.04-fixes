# QIDI Q2 — firmware audit and local fixes

📖 **Read the full story**

- 🇬🇧 [English – Inside the QIDI Q2 Firmware](Description.md)
- 🇩🇪 [Deutsch – QIDI Q2 im Firmware-Check](Beschreibung.md)
- [Known issues — upstream reports, local findings and validation status](KNOWN_ISSUES.md)

Independent technical investigation of the QIDI Q2 stock firmware. The project documents observed defects, upstream fixes, local workarounds and measured results without replacing the original printer control stack.

**Tested device:** one QIDI Q2 with QIDI Box, SoC package `QD_Q2_SOC_01.01.03.04_20261123_Release_NA`, investigated 11–12 December 2026 with follow-up tests on 17–19 December. Other firmware versions and package variants are outside the current validation scope.

**Status: research and experimental fixes, not a production-ready firmware distribution.** The manually performed changes and the newly packaged tools have different validation levels.

## Start with your AI assistant

Use ChatGPT, Claude or another capable assistant as an interactive guide. You do not need to understand every patch or install all of them. Copy this prompt into your assistant:

```text
I own a QIDI Q2.
Read https://github.com/jeanger/qidi-q2-firmware-01.01.03.04-fixes
and its AGENTS.md. Identify the exact commit SHA and use that revision throughout. Guide me interactively in my language.
Verify my hardware and installed firmware before proposing fixes.
Start read-only. Work one step at a time, wait for my command
output, and ask before each modification. Recommend only fixes
relevant to my goal. If you cannot access a required file, ask me
to attach it rather than guessing.
```

For example, add: “I want the QIDI Box card back in Fluidd (F17)” or “I only want to check the accelerometer (F01).” The assistant should follow [AGENTS.md](AGENTS.md) and the linked documentation, using the same repository revision throughout. If your assistant cannot read GitHub directly, download the repository archive and attach the relevant files. It does not get SSH access from a link; you run the commands on the identified computer or explicitly authorize an available tool. AI guidance cannot certify a hardware modification or guarantee recovery.

[Report your own results using the Device test report template](https://github.com/jeanger/qidi-q2-firmware-01.01.03.04-fixes/issues/new/choose) — including blocked installations or offline-only results. English or German is fine.

## QIDI Box in Fluidd (F17)

![QIDI Box card showing four filament slots, RFID, Load/Unload, material editing and successful operation status](patches/fluidd/box-card-0.5.2.webp)

Live view of the experimental F17 v0.5.2 add-on on the tested Q2. [Implementation, full dashboard screenshot and installation notes](patches/fluidd/README.md).

[QIDI Box research notes](docs/qidibox/README.md) — firmware internals, state-machine analysis and unresolved filament-handling issues.

[MCU firmware research](docs/mcu/README.md) — the five package applications, USB/RS485 Box architecture, mainboard, toolhead, Buffer and offline validation. [Extended comparison](docs/mcu/extended-emulation-2026-12-25.md): 129 named USB Box functions and 209 reported emulator tests. Documentation only.

[Klipper-fork reverse-engineering research](docs/reverse-engineering/README.md) — [system architecture](docs/reverse-engineering/system-architecture.md), [native module roles](docs/reverse-engineering/module-inventory.md), [host interfaces](docs/reverse-engineering/interfaces.md), upstream comparison, research register and follow-up analysis of 49 privately recorded host research findings, motion and thermal safety review. [Fourth-pass extension research](docs/reverse-engineering/phase4-patchability.md) and [V1 state model](docs/qidibox/v1-state-model.md). Documentation only; no replacement firmware or new installable patches.

## Findings inventory

F14 is absent from the current numbering; no finding is documented under that identifier.

| Finding | Classification | Evidence and limitations |
|---|---|---|
| [F01: LIS2DW sampling](docs/01-accelerometer.md) | Firmware defect | 389.08 → 1598.35 Hz; recorded flash read-back verification |
| [F02: AI application](docs/02-algo-app.md) | Startup failure; packaging defect reported independently | Service disabled on test printer, not repaired |
| [F03: Rockchip initialization](docs/03-rockchip.md) | Integration defect and optional workaround | Async/noatime verified after reboot; optional config writeback triggered by a test file and two normal SAVE_CONFIG runs; SAVE_CONFIG_QD trigger, reboot persistence and power-loss recovery untested |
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
| [F16: ZRAM and memory management](docs/16-zram.md) | Optional system optimization; deferred | No implementation. Kernel 5.10.160, 296 MiB available in latest idle snapshot; swap/ZRAM support apparently absent but build config unverified. |
| [F17: Fluidd Box integration](patches/fluidd/README.md) | Separate experimental UI add-on | Native card, RFID, catalog editor and Load/Unload tested on one Q2; v0.5.2 fixes partial Vuex task handling; v0.5.3 adds local instance binding (offline regression passed; installed and initial UI check reported successful on one Q2). Live instance-switch handling remains unverified. External spool write and persistence unverified. |
| [F18: Box stepper in PAUSE](patches/pause/README.md) | Confirmed incorrect motor name | One-line change for four exact macro baselines (audited base with F04, plus F15 and L01 variants); offline rendering passed; installed on the F15 + L01 baseline per operator, modified pause path unverified on hardware. Other baselines tested offline with synthetic fixtures only. |
| [F19: Box feed synchronization](docs/19-box-sync.md) | Open investigation, no patch | Silent extrusion loss remains unexplained. A monitored XYZ calibration cube printed cleanly from the same Box slot at 210 °C with the lid removed. |
| [F20: Reduced startup purge](docs/20-reduced-startup-purge.md) | Optional experiment; work in progress / investigation | Two-line offline candidate reduces CLEAR_NOZZLE forward extrusion at normal print start from 85 to 45 mm; synthetic tests only; no installation or measured savings. |
| [F21: QIDI / KlipperScreen dual UI](patches/klipperscreen/README.md) | Optional experimental UI extension; upstream adaptation | Exact installer diff reproduced offline; installed on one Q2, swipe switching reported before reboot and stock UI/gesture service verified after reboot. Package staging, complete print/Box validation and full rollback remain pending. |
| [F22: Persistent Box unload state](docs/22-box-unload-recovery.md) | Reproduced state inconsistency; secondary validation defect confirmed offline | QDE_004_009 survived restart. Two-field reset caused shutdown on next Load; workaround withdrawn. [Binary analysis](docs/qidibox/f22-unload-state-machine.md) confirms missing empty-slot check; initial trigger and safe recovery remain open. |

**Optional localization (L):** [L01 / L02 — English console and log messages](patches/localization/README.md). Startup and selected translated messages verified on one Q2 with F13/F15; L02 requires the exact F13 probe baseline. No complete translation or full post-patch print validation.

[18 December recalibration and comparison](evidence/recalibration/README.md): corrected sample rate remains ~1598 Hz; repeated X peak at 51.5 Hz, Y peak at 49.9 Hz. Machine-specific MZV trial persisted after restart. Subjective cube differences remained marginal.

The measured accelerometer sample rate improved by a factor of 4.11. This is not a quantitative measure of print-quality improvement. The operator reported smoother prints, but no controlled print-quality comparison was performed.

## Principal firmware fix: toolhead LIS2DW

The most significant measured correction is the toolhead MCU FIFO fix, not the host tuning. See the [recorded toolhead flash and verification procedure](patches/toolhead/README.md), including exact binary and tool hashes, upstream attribution and recovery limitations. The [original CSV captures and analysis](evidence/accelerometer/README.md) independently reproduce the measured rate improvement.

## Start here

- [Test baseline](docs/baseline.md) — firmware, hardware and scope.
- [Fix tools and configuration templates](patches/README.md) — preview-first, separately selected helpers with rollback guidance.
- [Local Klipper includes](patches/klipper/README.md) — select the M204 fix, electronics sensors or optional lower acceleration separately.
- [Filesystem and network workarounds](patches/host/network-filesystem.md) — specific installation considerations.
- [Validation and recovery](docs/validation.md) and [technical review](docs/review.md) — completed checks and remaining work.
- [Evidence](evidence/README.md) and [references](docs/references.md) — recorded measurements, anonymized excerpts and community attribution.

Run the public offline checks from a local repository checkout, **not on the printer**. Use Bash, Python 3.9+ (with Jinja2 for macro rendering), and a modern Node.js (tested with Node 24). On Windows, a local WSL or compatible Bash environment with the required tools is suitable:

```sh
bash tools/check_repo.sh
```

The command checks shell syntax, runs public Python fixture tests and runs the F17 Node syntax and mocked UI/protocol tests. Read any reported skips (Jinja2 is required for the macro rendering test). The private-source tests for individual fixes require the exact matching local originals and are documented separately. No printer connection or root access is required; passing these checks does not certify hardware safety.

## Safety and scope

No automatic MCU flashing or all-in-one installer is provided. Review the code locally, verify the installed firmware independently, make off-device backups and ensure a working recovery path. Never make changes while the machine is heating, moving or printing. The preflight check is a status snapshot, not an interlock. Preserve all thermal protections and endstops. Never raise motion limits. The optional F08 reduction requires a separate decision. Never rely on AI detection for safe operation.

Keep the vendor mesh procedure unless the complete print and purge paths are compatible with adaptive meshing. Power-loss recovery after the filesystem changes and a full eMMC restore remain untested. The tools may affect cloud access, support and recording features; do not assume disabling selected services guarantees network isolation.

This project is independent and not affiliated with QIDI. Do not publish proprietary firmware images, complete vendor source trees, credentials or private device backups. Contributions should include exact versions, reproduction steps and sanitized evidence. See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md) and [LICENSING.md](LICENSING.md).

Original project material is available under the [MIT License](LICENSE), with existing GPLv3, AGPLv3 and third-party terms preserved. See [licensing scope and exceptions](LICENSING.md).
