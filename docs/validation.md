# Validation, recovery and update policy

| Check | Status |
|---|---|
| Toolhead application read-back / unchanged bootloader | Recorded verified; [procedure](../patches/toolhead/README.md) |
| Complete stock toolhead restore | Not demonstrated |
| Off-device transfer of toolhead snapshot | Not confirmed by retained notes |
| Sampling before/after | Measured and recomputed from [original captures](../evidence/accelerometer/README.md) |
| Recalibration | Completed; both post-patch spectra published |
| [F08 M204](08-m204.md) | Verified at the console with the existing maximum and the separate 6000 mm/s² trial. Later cube subjectively worse; cause not isolated. Matched print comparison and Box regression pending. |
| [F09 monitoring](09-electronics.md) | Host and THR readings observed. Mainboard sensor startup failure and return to ready after rollback verified. Box MCU untested. |
| [F10 / F11](../patches/box/README.md#evidence) | One Box, service restart and Fluidd 40 °C entry verified. Zero reported by operator. 12 offline tests with private originals. No live limit tests. |
| [F12 saved variables](../patches/variables/README.md#device-test) | 12 offline tests. One Q2 returned to ready and restored the exact original bytes after a beep setting round trip. Startup timestamp change unexplained. [Further offline research](qidibox/persistence-and-concurrency.md) verifies native bypass paths and incomplete-file acceptance; lost update modeled, no real concurrency or power-loss test. |
| [Offline ARM64 host lab / F12-Box research](qidibox/offline-test-environment.md) | Operator-reported native direct writer and synthetic Load comparisons passed; original-module full-host baseline reached ready with synthetic MCU replies and two UI/AI services omitted. Subsequent operator-run private candidate lifecycle: three ready stages, synthetic native and G-code writes, persistence after internal restart and class-method restoration after removal verified. Candidate not published or hardware-tested. Published host helper subsequently passed isolation and full-host file-mode baseline (explicit ready/completion markers, exit 0) on the same operator-prepared WSL/ARM64 lab. Independent rebuild and public dictionary extractor on real images unverified. |
| [Experimental Rust diagnostics](../experimental/arm64-validation-2026-12-27.md) | 7 q2-observe and 16 q2-state tests, Clippy, static AArch64 builds and guest functional runs passed per operator. On 27 December q2-observe completed bounded cold/idle native Q2 runs as an unprivileged user: memory, real variable-file metadata and sampled process overhead (468 KiB RSS / 460 KiB PSS). No persistent installation or new printer patch. Printing/load validation and real q2-state capture replay remain open; the private F12-Box wrapper remains offline only. |
| [F13 probe retries](../patches/probe/README.md#device-test) | Ten offline tests. Normal homing and probing on one Q2; 20 measurements with 0.011250 mm range. No live retry or isolated full-mesh validation. Later Voron cube completed (operator report), with poorer subjective appearance; cause not isolated. |
| [F15 temporary Z offsets](../patches/z-offset/README.md#device-test) | 14 offline tests. Ready, explicit/temporary zero and state restoration observed on one Q2. Saved zero unchanged. Full print, live nonzero-offset cancellation and actual pause/resume untested. |
| [F16 ZRAM and memory management](16-zram.md) | Deferred, no patch or active swap. Kernel 5.10.160, 487 MiB RAM and 296 MiB available in an idle snapshot; `/proc/swaps` and module tree absent. Kernel build configuration and `CONFIG_SWAP` unverified. |
| [L01 / L02 localization](../patches/localization/README.md) | Exact F15/F13 baseline accepted; L02 ten modified files, verified backups and hashes, services active and selected English startup messages observed. Offline rollback on both macro variants; no full post-L02 print, live rollback or proprietary-client regression test. |
| [18 December recalibration](../evidence/recalibration/README.md) | Six stationary captures ~1598 Hz, matching repeated X peak, Y scan, MZV trial persisted after restart. Subjective cube comparison inconclusive. |
| [F17](../patches/fluidd/README.md) | Native card, RFID and editor reported working on one Q2; slot color round trip confirmed via API. Native Load confirmed in console, Unload returned idle; v0.5.1 needed reload, v0.5.2 repeat cycle reported working after full-status correction. v0.5.3 local instance/connection binding: offline regression passed; installed on the audit Q2 on 19 December 2026, downloaded JS SHA-256 verified and initial UI check reported successful by the operator. Live instance-switch handling and post-update native operations remain unverified. External spool write, Eject, failed-flow and live print regression untested. Material persistence and touch-display synchronization unverified. |
| [F18](../patches/pause/README.md) | Exact diff and all other bytes verified on the F15 + L01 baseline; synthetic Jinja cases passed. Audited-base, F15 and audited-base + L01 baselines accepted by exact hash with derived, anchored output hashes; checked only with synthetic public fixtures, no private copy. Installed per operator on F15 + L01; corrected PAUSE path not verified on hardware. L02 0.2.1 check/rollback over F18 tested with synthetic fixtures only. |
| [F19](19-box-sync.md) | Post-F18 print continued without extrusion and was cancelled; temperature and API snapshots recorded. A supervised XYZ calibration cube from the same Box slot finished cleanly at 210 °C with the lid removed. Different conditions leave the cause unresolved. No F19 patch. |
| [F20 reduced startup purge](20-reduced-startup-purge.md) | Read-only macro and module-string findings; exact-input generator with synthetic scope, rejection and Jinja tests. Full private source and live printer trial pending; no installation, measured waste reduction or Box regression. |
| [F22 persistent Box unload state](22-box-unload-recovery.md) | Reproduced across host restart. Two-field reset cleared reported slot but next normal Load caused Klipper shutdown. Functional validation failed; workaround withdrawn. Stock comparison and safe recovery unresolved. |
| Adaptive 3×3 mesh | Two saved profiles verified |
| Cold boot / internal Voron Cube | Completed before F08/F09 |
| QIDI Box initialization | Observed |
| AI service disabled | Verified; AI unavailable |
| Async/noatime after reboot | Verified; 19 December ext4 options included delalloc, auto_da_alloc, data=ordered, commit=5, barrier, errors=continue. |
| [Optional configuration writeback](../patches/host/network-filesystem.md#optional-configuration-writeback-mitigation-f03--audit-a-04) | Operator-reported manual installation on Debian 11/systemd 247.3-7+deb11u4; test-file trigger at 14:08:53; two normal SAVE_CONFIG triggers at 14:25:08 (status 0 and test profile saved) and 14:26:22 (test profile removed), CET, 19 December 2026. SAVE_CONFIG_QD trigger, reboot persistence, sustained load and power-loss recovery unverified. Two seconds is the configured delay, not a measured durability bound. |
| SAVE_CONFIG_QD patch | Offline syntax and synthetic logic tests passed; next-print behavior unverified |
| Newly packaged shell helpers and preflight API queries | Physical execution untested |
| Adaptive mesh purge/edge/multi-object fallback | Unverified |
| Exact firmware variants beyond the audited NA package | Untested |
| Power-loss recovery | Untested |
| Wired Ethernet, USB ADB, full camera/timelapse regression | Untested |
| Sustained worst-case load | Untested |
| Full eMMC restore | Untested |

## Read-only follow-up on 19 December 2026

Operator-reported SHA-256 prefixes, matched to the published expected digests (prefixes only, not a new independent full-file verification):

| File | Reported prefix | Matching published variant |
|---|---|---|
| gcode_macro.cfg | `9561860c…` | F04 + F15 + L01 0.1.2 + F18 |
| probe.py | `7592b271…` | F13 + L02 |
| gcode_move.py | `d85694a1…` | F15 patched counterpart |

The reported hashes support the presence of the complete F15 pair; L02 on the device remains 0.2.0, not the published 0.2.1. The audit reports printer.cfg line 569 contains `on_error_gcode: CANCEL_PRINT`; the [F13/F15 interaction](../patches/probe/README.md) is a source-based risk assessment, not a live fault test. The current unrotated klippy.log had zero matches for "Timer too close" or "Missed scheduling"; no F11 rejection messages were found in the searched klippy.log* files. Neither finding proves absence of stalls or heater-limit violations. Compiled-module string evidence is described in the [F11 notes](../patches/box/README.md).

Before changing anything, keep off-device backups of original files, configs, service states, a consistent Moonraker database, vendor package and verified toolhead snapshots. Local backups written by helpers are not a substitute; copy them off-device securely. QIDI issue #43 independently reports deletion of configuration and calibration files during updates on 01.01.03.02 and 01.01.03.04. A firmware version check alone is not proof that a package matches the running files. An application snapshot is not a full flash backup. Plan full eMMC imaging offline with a proven restore procedure. Never publish raw private backups.

Inspect diffs, retain ownership/mode, validate syntax, restart only idle/cold, and verify readiness. Review updates for relevant security/safety fixes; compare package contents before upgrading. Updates can replace patches and calibration. Do not blindly apply changes to another version.
