# Known issues — QIDI Q2

Snapshot: 19 December 2026. Independent community-maintained index, not an official QIDI defect list or a compatibility guarantee.

Local validation scope: one Q2 with one QIDI Box, SoC package `QD_Q2_SOC_01.01.03.04_20261123_Release_NA`. See [baseline](docs/baseline.md), [validation](docs/validation.md) and [README](README.md). Reports about older releases or multiple Boxes must not be assumed to reproduce on this baseline.

## Evidence and status

- **Reported:** external report; no independent local reproduction established by this index.
- **Code-confirmed:** specific implementation defect inspected locally.
- **Reproduced:** observed on the documented test device.
- **Correction / mitigation:** local change available; a mitigation does not repair the underlying defect.
- **Offline validated / hardware validated:** separate evidence levels; hardware validation applies only to the tested path and configuration.
- **Vendor fixed:** requires evidence of a vendor correction and relevant version. A closed issue alone is insufficient.

## Official tracker snapshot

Source: [QIDITECH/QIDI_Q2 issue tracker](https://github.com/QIDITECH/QIDI_Q2/issues). Issue titles and open/closed state retrieved directly from the GitHub API on the snapshot date. The descriptions are reporter claims, not necessarily confirmed defects. The table includes historical closed entries and requests; it is not a count of current firmware bugs. Comments and closure reasons have not been comprehensively audited.

### Filament handling and QIDI Box

| Upstream | Report / title | Tracker state | Local relationship |
|---|---|---|---|
| [#46](https://github.com/QIDITECH/QIDI_Q2/issues/46) | Title: Box spool runout at end of print leaves filament loaded in extruder; empty slot cannot be unloaded from touchscreen | open | Similar empty-slot/unload symptom reproduced locally; corrected offline analysis fits the inlet opening during unloading rather than a spool end during printing; physical cause and safe recovery remain open. See [F22](docs/22-box-unload-recovery.md). |
| [#41](https://github.com/QIDITECH/QIDI_Q2/issues/41) | QDE_004_013 "Detected wrapping filament" fires periodically on a healthy feed path (single-colour print, no tangle, resume always works) | open | Both logs show an invalid Box motor name in PAUSE followed three seconds later by QDE_004_013 (slot0 upstream, slot2 locally). [F18](patches/pause/README.md) corrects the name only. The alert trigger remains unknown. |
| [#35](https://github.com/QIDITECH/QIDI_Q2/issues/35) | Unnable to recognize fillament when printing from spool | open | Not independently assessed in this index. |
| [#32](https://github.com/QIDITECH/QIDI_Q2/issues/32) | Box runout during a multicolour print: auto refill never starts, and the next tool change crashes Klipper (`'BoxExtruderStepper' object has no attribute 'loaded_stepper'`) | open | Related to F19 investigation; distinct runout scenario. |
| [#29](https://github.com/QIDITECH/QIDI_Q2/issues/29) | Q2 firmware 01.01.03.01: external filament loading fails with “Unable to parse 'slot16' as a literal” | open | Not independently assessed in this index. |
| [#26](https://github.com/QIDITECH/QIDI_Q2/issues/26) | Insufficient temperature for purging filament when changing materials (e.g. ABS->PETG->PLA) | open | Not independently assessed in this index. |
| [#24](https://github.com/QIDITECH/QIDI_Q2/issues/24) | Broken Multi Material Qidi Box 01.01.02.04 | open | Not independently assessed in this index. |
| [#19](https://github.com/QIDITECH/QIDI_Q2/issues/19) | Qidi box fail after last firmware upgrade 01.01.02.02 | open | Like [F19](docs/19-box-sync.md), motion continued without extrusion. The reporter also saw automatic loading fail and reported success with an external spool. That comparison remains untested locally. |
| [#10](https://github.com/QIDITECH/QIDI_Q2/issues/10) | Update gcode_macro.cfg for Q2/Q2C with QiDi Box | open | Potential collision report; do not apply movement changes without geometry checks. |

### MCU communication, heaters and updates

| Upstream | Report / title | Tracker state | Local relationship |
|---|---|---|---|
| [#45](https://github.com/QIDITECH/QIDI_Q2/issues/45) | oidi 2c | open | Not independently assessed in this index. |
| [#44](https://github.com/QIDITECH/QIDI_Q2/issues/44) | Q2 SOC update resets crowsnest.conf to a camera device that does not exist on (some) Q2 units - webcam is gone after every update | open | Related to #43; no local fix validated. |
| [#43](https://github.com/QIDITECH/QIDI_Q2/issues/43) | Q2 SOC update (01.01.03.02, 01.01.03.04) deletes the whole printer_data/config, including the SAVE_CONFIG block (input shaper, PID, bed mesh) and all user files | open | Back up configuration off-device before updates; no update-preservation patch validated. |
| [#39](https://github.com/QIDITECH/QIDI_Q2/issues/39) | Toolhead (THR) firmware: LIS2DW accelerometer delivers ~390 Hz instead of 1600 Hz (missing Klipper fix 6269dda) | open | [F01](docs/01-accelerometer.md): measured correction on one device; upstream fix and flash read-back documented. |
| [#36](https://github.com/QIDITECH/QIDI_Q2/issues/36) | Q2 firmware 01.01.03.02 and 01.01.03.04: algo_app (AI / spaghetti detection) crash-loops - all compiled .so modules missing from the SOC package | open | [F02](docs/02-algo-app.md): startup failure reproduced; disabling service is mitigation, not repair. |
| [#34](https://github.com/QIDITECH/QIDI_Q2/issues/34) | `MCU 'mcu_boxN' shutdown: Scheduled digital out event will exceed max_duration` / `Missed scheduling of next digital out event` when Box heaters run during a print: the heater keep-alive margin is only ~0.65 s | open | Do not relax heater watchdog protections as a workaround. |
| [#33](https://github.com/QIDITECH/QIDI_Q2/issues/33) | Q2 with 3+ Boxes: `Error during homing b_endstop: Communication timeout during homing` every few hundred tool changes; raising `TRSYNC_TIMEOUT` to 0.25 s fixes it | open | Reported timeout workaround is not validated here; do not change safety timing blindly. |
| [#31](https://github.com/QIDITECH/QIDI_Q2/issues/31) | Q2 with firmware 01.01.03.01: Polar Cooler and Exhaust fan not shutting down | open | Not independently assessed in this index. |
| [#28](https://github.com/QIDITECH/QIDI_Q2/issues/28) | Ethernet MAC address changes after DHCP initialization | open | [F06](docs/06-network.md): local workaround; wired validation pending. |
| [#27](https://github.com/QIDITECH/QIDI_Q2/issues/27) | Upgrade from 1.x to 01.01.02.x skips MCU/THR/BOX flashing: preinst only copies unversioned firmware file names | open | Related to #16; do not flash blindly. |
| [#25](https://github.com/QIDITECH/QIDI_Q2/issues/25) | box.cfg heater fan thresholds (`heater_temp_box_heater_fan_0` and `_1`) silently revert to factory default (35) after some time | open | Not independently assessed in this index. |
| [#16](https://github.com/QIDITECH/QIDI_Q2/issues/16) | After Update Problem | open | Not independently assessed in this index. |
| [#15](https://github.com/QIDITECH/QIDI_Q2/issues/15) | Firmware version 01.01.02.01: No such file or directory '/dev_info.txt' leads to moonraker being unresponsive | open | Not independently assessed in this index. |
| [#13](https://github.com/QIDITECH/QIDI_Q2/issues/13) | mcu_box1 running KLP_MCU_MKS_V2_1.1.3 freezes randomly | open | Not independently assessed in this index. |
| [#42](https://github.com/QIDITECH/QIDI_Q2/issues/42) | Q2: the KAMP mesh override always probes the full bed in Y, so adaptive meshing never shrinks to the part | open | [F04](docs/04-adaptive-mesh.md): experimental alternative; verify purge geometry. |

### User interface, printing and connectivity

| Upstream | Report / title | Tracker state | Local relationship |
|---|---|---|---|
| [#40](https://github.com/QIDITECH/QIDI_Q2/issues/40) | Qidi Box no longer working under Fluidd | open | [F17](patches/fluidd/README.md): independent UI add-on, tested on one Q2. |
| [#37](https://github.com/QIDITECH/QIDI_Q2/issues/37) | Q2 01.01.03.02: Change/Load/Unload popup on the filament screen is too narrow, button labels are clipped | open | Not independently assessed in this index. |
| [#23](https://github.com/QIDITECH/QIDI_Q2/issues/23) | QIDI BOX HEATER [Heater Box1] target blocked by Web UI validation ("Min or 0") after firmware update | open | [F10/F11](patches/box/README.md): paired local changes; boundary tests offline. |
| [#22](https://github.com/QIDITECH/QIDI_Q2/issues/22) | Won't print from web or slicer 1.1.2.3 | open | Not independently assessed in this index. |
| [#18](https://github.com/QIDITECH/QIDI_Q2/issues/18) | Cant set QidiBox temp | open | Related to #23; see F10/F11. |
| [#9](https://github.com/QIDITECH/QIDI_Q2/issues/9) | Z offset reset | open | [F15](patches/z-offset/README.md): related persistence path; early cancellation with nonzero offset untested. |
| [#7](https://github.com/QIDITECH/QIDI_Q2/issues/7) | Screen freeze with fw v1.1.1.1 | open | Not independently assessed in this index. |
| [#3](https://github.com/QIDITECH/QIDI_Q2/issues/3) | Hidden Wi-Fi SSID support (connection lost after reboot) | open | Not independently assessed in this index. |
| [#8](https://github.com/QIDITECH/QIDI_Q2/issues/8) | Bed Mesh 3D visualization missing in QIDI-modified Fluidd v1.30.4 | closed | Closed upstream; closure does not establish a vendor firmware fix. |
| [#17](https://github.com/QIDITECH/QIDI_Q2/issues/17) | Thumbnals with the latest updates | closed | Not independently assessed in this index. |
| [#14](https://github.com/QIDITECH/QIDI_Q2/issues/14) | 1.1.2.1 not printing any gcode | closed | Not independently assessed in this index. |
| [#21](https://github.com/QIDITECH/QIDI_Q2/issues/21) | QIDI MAX 4 config header at 1.1.2.3 and upper | closed | Not independently assessed in this index. |

### Requests, calibration suggestions and historical pull requests

| Upstream | Report / title | Tracker state | Local relationship |
|---|---|---|---|
| [#38](https://github.com/QIDITECH/QIDI_Q2/issues/38) | Feature request: Ukrainian language for the screen UI (I can provide the translation) | open | Not independently assessed in this index. |
| [#30](https://github.com/QIDITECH/QIDI_Q2/issues/30) | Turn off motherboard fan when idle | open | Not independently assessed in this index. |
| [#20](https://github.com/QIDITECH/QIDI_Q2/issues/20) | High-quality translation for the Russian language | open | Not independently assessed in this index. |
| [#12](https://github.com/QIDITECH/QIDI_Q2/issues/12) | fix(ams): expand official filament list for connected q2 devices | closed | Not independently assessed in this index. |
| [#11](https://github.com/QIDITECH/QIDI_Q2/issues/11) | fix(config): restore q2 pause cooldown and service guardrails | closed | Not independently assessed in this index. |
| [#6](https://github.com/QIDITECH/QIDI_Q2/issues/6) | Feature Request: Add Support for OpenTag3D NFC Tags | closed | Not independently assessed in this index. |
| [#5](https://github.com/QIDITECH/QIDI_Q2/issues/5) | Calibrate extruder rotation distance | open | Not independently assessed in this index. |
| [#4](https://github.com/QIDITECH/QIDI_Q2/issues/4) | TRADUCTION | open | Not independently assessed in this index. |
| [#2](https://github.com/QIDITECH/QIDI_Q2/issues/2) | Toolhead pinout is needed | open | Not independently assessed in this index. |
| [#1](https://github.com/QIDITECH/QIDI_Q2/issues/1) | Klipper source | open | Not independently assessed in this index. |

## Additional local findings and changes

The [README finding table](README.md#findings-inventory) is the authoritative local inventory and links to detailed evidence. Not all changes are bug fixes.

| Finding | Classification and current evidence |
|---|---|
| [F03](docs/03-rockchip.md) | Integration defect; filesystem workaround verified after reboot; optional configuration writeback triggered by a test file and two normal SAVE_CONFIG runs; SAVE_CONFIG_QD trigger, reboot persistence and power-loss recovery untested. |
| [F05](docs/05-save-config.md) | Pending-status inconsistency after F04; offline tests, live verification pending. |
| [F07](docs/07-host-tuning.md) | Optional resource management, not a proven performance fix. |
| [F08](docs/08-m204.md) | Macro defect; console checks passed; optional acceleration trial is separate. |
| [F09](docs/09-electronics.md) | Optional monitoring; unsupported mainboard sensor rolled back. |
| [F12](patches/variables/README.md) | In-place persistence risk; atomic replacement tested locally for the Python path. [Native Box writers bypass F12](docs/qidibox/persistence-and-concurrency.md); lost update demonstrated with modeled writer, real concurrency and power-loss behaviour untested. |
| [F13](patches/probe/README.md) | Retry logic correction; offline tests and normal probing, hardware retry path untested. Review F15 before or alongside F13 because PRINT_START errors can reach the Z-offset save path. |
| [F18](patches/pause/README.md) | Incorrect motor name confirmed; offline rendering passed, installed pause path not hardware validated. |
| [F16](docs/16-zram.md) | Deferred optional memory optimization; no implementation or kernel replacement. |
| [F19](docs/19-box-sync.md) | Motion continued without extrusion at 230 °C. A monitored XYZ calibration cube from the same Box slot finished cleanly at 210 °C with the lid removed. The exposed buffer fields stayed zero/false even on the clean run. Cause unresolved, no patch. |
| [F22](docs/22-box-unload-recovery.md) | Persistent unload state after QDE_004_009. Two-field reset cleared stale slot but next Load caused shutdown; [binary inspection](docs/qidibox/f22-unload-state-machine.md) confirms the secondary empty-slot validation defect. Workaround withdrawn; corrected tests fit an inlet transition during unload, persistent hub indication; historical MCU startup observations now support a persistent input-path fault rather than solely stale host state. Physical component cause and safe recovery unresolved. See [hub diagnostics](docs/qidibox/f22-hub-sensor-diagnostics.md). |
| [L01/L02](patches/localization/README.md) | Optional localization, selected messages verified. |

## Investigation priorities

1. Track the wrapping pause (#41) separately from silent extrusion loss (#19, F19). Compare Box and external feed using the same spool, model, print settings and similar chamber temperatures under supervision. Record actual filament movement alongside telemetry.
2. #29/#32/#46/#26: investigate external-spool, runout and material-change state transitions separately.
3. #43/#44/#27: investigate update preservation and component-version compatibility without destructive update experiments on the working printer.
4. #34/#33/#13: collect logs and exact multi-Box configurations; preserve heater watchdogs and homing protections.

These are project priorities, not severity ratings or promises of fixes.

## Community reports

Additional leads, not independently verified here: [start G-code and purge](https://www.reddit.com/r/QidiTech3D/comments/1sd59m9/q2_is_frustrating/), [update failure](https://www.reddit.com/r/QidiTech3D/comments/1twrzz4/firmware_update_bricking_q2s/), [forced leveling](https://www.reddit.com/r/QidiTech3D/comments/1xu0dao/qidi_q2_forced_bed_levelling_firmware_bug/), [external spool firmware reports](https://www.reddit.com/r/QidiTech3D/comments/1xjs8mx/q2_firmware_v01010301_and_v01010302_without_box/), [Box communication reports](https://www.reddit.com/r/QidiTech3D/comments/1plwczc/qidi_q2_and_qidi_box_issues/).

## Contributing evidence

Report exact SoC and MCU versions, Box count, material, slicer version, reproduction steps, stock or modified configuration, installed F-numbers, expected and actual behaviour, and sanitized logs. Reports from other QIDI models and firmware versions are welcome, but must be labelled separately. Use the [device test report template](https://github.com/jeanger/qidi-q2-firmware-01.01.03.04-fixes/issues/new/choose) or [Discussions](https://github.com/jeanger/qidi-q2-firmware-01.01.03.04-fixes/discussions). See [CONTRIBUTING](CONTRIBUTING.md) and [AGENTS](AGENTS.md). Do not publish credentials or private device backups. Start read-only; never disable safety protections to reproduce an issue.
