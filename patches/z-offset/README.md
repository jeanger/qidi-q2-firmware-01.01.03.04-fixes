# F15 — Prevent temporary Z offsets from being persisted

18 December 2026 · QIDI Q2 · QD_Q2_SOC_01.01.03.04_20261123_Release_NA

In the audited macros, PRINT_START resets the G-code Z offset to zero before loading the saved value later in startup. CANCEL_PRINT calls save_zoffset before its cleanup reset, and PRINT_END calls the same save macro. If cancellation occurs between the startup reset and reloading the saved value, the original save macro can write that temporary zero over a previously stored nonzero offset. The overwrite was reproduced offline; no actual loss of calibration has been established on this printer.

[F15.patch](F15.patch) adapts [Q2 Tweaked's Z-offset persistence module](https://github.com/muchak1994-lpg/qidi-q2-0204-tweaked/blob/0fc11f53d1122459c6391c7bb9db195e01efad78/modules/z-offset-persistence/module.json) to the exact local source files. Its gcode_move.py stock hash matches the audited module, but the macro hash differs. Treat the two files as a required pair, independent of F13.

- The new status field q2_z_offset_valid begins as false. Explicit Z or Z_ADJUST sets it true unless Q2_TEMPORARY is nonzero. The documented parameter values are 0 and 1; this implementation does not constrain the integer to that range. XY-only offset commands leave the Z flag alone.
- The startup and cancellation cleanup resets are marked temporary. save_zoffset requires the validity flag in addition to the existing upper-bound check.
- SAVE_GCODE_STATE and RESTORE_GCODE_STATE retain the flag with the coordinate state, including in the pause/resume mechanism. Restoration defaults to false if the state lacks the flag.
- Explicit zero remains valid. M290 still adjusts the offset. The explicit calibration actions M4029 and M4032 save zero directly; M4030 resets the active offset without directly saving. These paths are unchanged. Other unmarked Z-setting commands can still affect persistence. No new plausibility bounds, sensor offset changes or motion changes are introduced.

The change does not prevent every kind of wrong offset. F12 protects persistence of bytes but cannot decide whether a value should be saved. F15 addresses the specific temporary-reset path, not physical probe calibration. Keep the vendor macros if no relevant issue exists or compatibility cannot be established.

The 19 December read-only follow-up reported `on_error_gcode: CANCEL_PRINT` in printer.cfg, and hash prefixes consistent with both components of F15 (macro with L01 and F18). A bounded F13 failure during PRINT_START can reach the cancellation/save_zoffset path; prefer F15 before or with F13 where compatible. The guard covers the temporary-reset window described above, not every possible cancellation state. See [F13](../probe/README.md) and [validation](../../docs/validation.md#read-only-follow-up-on-19-december-2026).

## Offline verification

Use an unprivileged Linux account with Python 3.9+, Jinja2 and GNU patch. Put private copies of both exact input files in one directory and preserve mixed line endings. The runner verifies the input and patch hashes, applies and reverses the patch in temporary copies, then runs the real Python methods with mocked printer dependencies and renders selected macros with Jinja2. It neither writes live settings nor connects to hardware.

```sh
python3 -I -B patches/z-offset/test_offline.py /path/to/expected-inputs
```

| File | Version | SHA-256 |
|---|---|---|
| gcode_move.py | Original | `7bd6f9e88f641f2157bc381c8ad5fb7985ae0c4314c9fd6eccaaa29e1e6a57d5` |
| gcode_move.py | Patched | `d85694a11692e7897c0816e11f17e1b6607be0eb9e037a6567b60feb166cd0fb` |
| gcode_macro.cfg | Audited base (contains F04) | `26e1971889b196095137bf2a30a7c4887c26c877cc32aa5e6465186805253314` |
| gcode_macro.cfg | Patched (contains F04) | `c3a70d58daab8a4eccf7bdd329a7b090d87c3dc16e344da7b0d78e25da12875c` |
| F15.patch | Patch | `7f54433f3865f1971bf05f2a2759f359bd6311737accd2d83883ec16fe6b4cbf` |

The audited macro baseline contains [F04](../../docs/04-adaptive-mesh.md); a true vendor macro has a different, unpublished hash and is rejected. Rolling back F18, L01 and F15 in the documented order returns the macro to `26e19…` (vendor state plus F04), not to the unmodified vendor macro. A complete macro rollback requires a separate verified pre-F04 backup or the exact matching file from the SoC package; verify other modifications and calibration before restoring it. Do not apply F04 solely to satisfy this hash.

Fourteen offline tests cover the original overwrite, early cancel, initial state, cleanup, normal reload, intentional zero, incremental adjustment, XY-only commands, existing upper-bound guard, save/restore of state, unchanged calibration and other macros, operation order and the three-line macro diff. They do not execute the full startup, pause, print or cancellation sequence.

## Device test

On 18 December, both expected input hashes matched (stock gcode_move.py and the audited base gcode_macro.cfg containing F04). The files and calibration/settings snapshots were backed up on and off the printer with matching digests. Both exact patched files were installed with Klipper stopped, original metadata retained and the Python candidate compiled. After startup, the printer returned to ready.

The operator followed a stationary zero-offset test through the console. API queries showed:

| State | Active G-code Z offset (mm) | q2_z_offset_valid |
|---|---:|---|
| After startup | 0.0 | false |
| Explicit zero (MOVE=0) | 0.0 | true |
| Save state, temporary zero and save_zoffset | 0.0 | false |
| Restore saved state (MOVE=0) | 0.0 | true |

The saved z_offset line was 0.0 before and after the temporary state check. There was no commanded physical displacement. Because the existing saved offset was already zero, this alone cannot distinguish skipping a write from writing the same value (F12 also skips unchanged bytes). The observed flag state confirms the status transitions, not a live nonzero-offset preservation test. The complete G-code console transcript was not retained. Actual cancellation, actual pause/resume, full post-F15 print and live rollback remain untested. Do not introduce a nonzero offset or a physical fault merely to prove this correction.

## Preparation and recovery

Prepare review copies away from any active configuration. After successful offline verification:

```sh
(
  set -eu
  dst=$(mktemp -d)
  cp /path/to/expected-inputs/gcode_move.py /path/to/expected-inputs/gcode_macro.cfg "$dst/"
  patch --binary --batch --forward --fuzz=0 -p1 -d "$dst" < patches/z-offset/F15.patch
  sha256sum "$dst/gcode_move.py" "$dst/gcode_macro.cfg"
)
```

Compare against the patched digests above. Follow [maintenance precautions](../README.md) and [interactive maintenance rules](../../AGENTS.md). Review additional included macros, slicer commands and local modifications first. Both files must match the exact expected input hashes immediately before installation; do not overwrite unrelated changes or combine this blindly with localization patches. [L01 localization 0.1.2](../localization/README.md) recognizes the exact F15 macro as an input baseline. Install F15 first if selected, then L01 and optional L02. [F18](../pause/README.md) is independent of F15 but, if used, is applied last to the macro. Before changing or rolling back F15, remove F18 (if present), L02 (if present) and L01 in that order; verify the F15 pair independently. No other macro combination is implied.

Verify a cold, idle printer with all heaters, including Box, off and no active/paused print or pending saves. Ensure exclusive local control and a recovery route. Stop Klipper and verify it has exited. Back up the exact originals, configuration/calibration data and saved variables privately on and off the device; verify hashes and retain metadata. Recorded target paths are /home/qidi/klipper/klippy/extras/gcode_move.py and /home/qidi/printer_data/config/klipper-macros-qd/gcode_macro.cfg. Keep backup files outside active include patterns.

Replace the pair only while stopped, preserving file ownership, permissions and line endings. Verify both digests and syntax before starting the service. Check readiness, logs, stored and active offset. If startup or checks fail, stop the cold idle service and restore both verified original modules with their metadata. Restore saved variables separately only if necessary, as that discards subsequent changes. Check readiness and the actual offsets before permitting any print. If uncertain, do not move or print.

The patched Python code (original copyright Kevin O’Connor, 2016–2021) and test runner are distributed under [GPLv3](../box/COPYING); retain original notices. The minimal macro diff is supplied for review and does not grant a license to the vendor's complete macro file. No complete vendor source or private configuration is distributed.
