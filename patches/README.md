# Fix tools and configuration templates

Target: the observed Q2 package QD_Q2_SOC_01.01.03.04_20261123_Release_NA only. Verify the installed version independently; a matching staged manifest is not proof. No one-click installer. Work on offline copies first, and back up the original files outside the printer. Never modify a heating, moving or printing unit.

Review all files locally before executing them. Keep any checkout used with root privileges root-owned and protected against modification by other users. Do not pipe downloaded scripts into a root shell. The host helpers require an explicit --apply and interactive confirmation, then query Moonraker for Klipper ready, no active/paused print, no reported motion/SD print, and all reported heaters off and at or below 45 C, including the expected extruder, bed and chamber. Missing or unexpected API data causes refusal. This threshold is a conservative maintenance choice, not a manufacturer limit; the query is a snapshot, not an interlock. Prevent new jobs, heating and manual movement throughout maintenance. Do not bypass a failed check.

## F08 / F09 — local Klipper includes

See [selection, validation and rollback](klipper/README.md) for the M204 fix, separate lower acceleration trial and optional host/THR monitoring. The mainboard MCU sensor failed during startup and is excluded.

## F04 / F05 — offline patch generator

```sh
python3 tools/prepare_patch.py adaptive-mesh ./gcode_macro.cfg
python3 tools/prepare_patch.py adaptive-mesh ./gcode_macro.cfg --output ./gcode_macro.cfg.patched
python3 tools/prepare_patch.py save-config ./configfile.py --output ./configfile.py.patched
python3 -m unittest discover -s tests -v
```

Without --output the generator prints a diff and SHA-256 values for the original and proposed files. It checks exact source anchors in the vendor G29 branch or the target Python method and preserves uniform LF/CRLF; output must be a new file. **F04 is experimental:** inspect the slicer and printer purge paths before considering it. A reduced object mesh can omit purge/extrusion paths. Keep the vendor mesh if compatibility is uncertain. It does not check the installed firmware, access the printer or install patches. Review output, verify original hash before copying back, preserve owner and permissions. Target originals are /home/qidi/printer_data/config/klipper-macros-qd/gcode_macro.cfg and /home/qidi/klipper/klippy/configfile.py. Restart Klipper only idle/cold. Restore the corresponding pre-change backup for rollback; F04 is already part of the audited macro baseline used by F15, L01 and F18, so removing F04 requires accounting for those later changes. F05 remains pending functional validation; do not install if other pending config changes are present without reviewing them.

## F02 — disable failing AI service

```sh
bash tools/mitigate_algo_app.sh
# Only after review and backup, as root on the idle printer:
bash tools/mitigate_algo_app.sh --apply
```

This checks the staged manifest, previews by default and requires explicit confirmation and a cold/idle status check. Applying also requires the observed service exit status and NumPy error in recent boot logs, and saves the previous service state. It is a mitigation, not a fix for missing libraries. AI detection is unavailable afterwards; camera/timelapse regression is untested. The wrapper itself has not been tested on the printer.

## F07 — host drop-ins

See [host templates](host/README.md) and the individual preview/install helper.

## F01 — MCU

Start with the [recorded toolhead flash procedure](toolhead/README.md), the principal firmware correction in this audit. It includes the pinned community flasher revision, recorded tool and binary hashes, non-erasing probe, application transfer, read-back verification and post-flash measurement. Follow the original community documentation and review upstream source before attempting it. No automated flasher or binary is included. Verify exact original binary hash and bootloader compatibility, retain verified external backups and a recovery route before considering any flash.

## F03 / F06 — filesystem and network helpers

See [filesystem and network workarounds](host/network-filesystem.md) for the Rockchip/root filesystem, TCP ADB, VPN/remote services and stable Ethernet MAC scripts, plus journald. Preview before applying; all new wrappers, including the exact preflight API queries, remain untested on physical hardware. See [technical review](../docs/review.md) for what the offline checks cover.

See [LICENSING.md](../LICENSING.md) for repository licensing and applicable upstream terms.

## F10 / F11 — QIDI Box

Review the [paired patch, offline checks and recovery steps](box/README.md). Keep target boundary tests offline.

## F12 — saved variables

[Review the patch, run the offline suite and check recovery requirements](variables/README.md). Use a private copy of the exact original Python module.

## F13 — probe retry handling

[Review the bounded retry patch, tests and device evidence](probe/README.md). Verify the probe module and sensor path; never induce physical probing failures to validate the correction.

## L — optional English localization

[Core L01 and extension L02](localization/README.md) translate selected QIDI console/log strings, using exact SHA-256 baselines and separate rollback stages. L01 accepts the documented original or F15 macro; L02 requires L01 and the F13-patched probe. L02 0.2.1 can be checked and rolled back while F18 is installed. The Python helpers are separate from the interactive shell wrappers: they require explicit positional actions and stopped services, not an automatic cold/idle query. Perform the repository's separate preflight and operator approvals, review dry-run output, and verify private off-device backups before use. Startup and selected translated output were verified on one device; full runtime validation remains pending.

## F15 — temporary Z-offset persistence

[Review both files, offline tests and device evidence](z-offset/README.md). Preserve calibration and saved variables; keep the two changes together. Do not induce failures or change physical offsets to test persistence.

## F16 — deferred memory optimization

[Investigation only](../docs/16-zram.md). No patch or implementation; current evidence does not justify kernel replacement.

## F17 — optional QIDI Box dashboard add-on

[Preview 0.5.3 (offline tested), compatibility hashes, offline preparation and rollback](fluidd/README.md). Original vendor bundle and catalog stay unchanged. Native supervised Box Load/Unload only; no direct motion commands, Eject or unattended installer. UI guards do not replace exclusive maintenance or hardware safety. See the [recalibration report](../evidence/recalibration/README.md) separately; its machine-specific settings are not a patch.

## F18 — Box stepper in PAUSE

[Minimal macro diff, exact hashes for four macro baselines, offline tests, install order and rollback](pause/README.md). Independent of F15 and L01; applied last to the macro and rolled back before L01 or F15. No change to sensor or buffer protection. Live pause verification pending. [F19](../docs/19-box-sync.md) investigates silent loss of extrusion separately; no F19 patch exists.

## F20 — reduced startup purge (work in progress)

[Investigation, exact-input offline preview and rollback](../docs/20-reduced-startup-purge.md). Optional two-line candidate, no device installation or measured benefit. Uses the existing offline generator; no new installer.

## F21 — experimental QIDI / KlipperScreen dual UI

[Recorded validation, exact upstream compatibility diff and limitations](klipperscreen/README.md). Based on jeecrypt/klipperscreen-q2, not a standalone or general deployment installer. Keep QIDI at boot; only supervised cold/idle UI tests. Package preparation, full print/Box validation and complete rollback remain pending. AGPL upstream terms apply to the diff.

## F22 — stale QIDI Box unload state

[Manual recovery and evidence](../docs/22-box-unload-recovery.md). No installer or firmware patch. Matching stale state only; verify the physical empty path, cold/idle readiness and private off-device backup before approved changes. No automated reset.
