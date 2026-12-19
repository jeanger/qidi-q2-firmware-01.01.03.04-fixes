# L — English localization (optional)

18 December 2026 · QIDI Q2 · audited NA SoC package 01.01.03.04

QIDI's extensions to Klipper and Moonraker emit a mixture of English and Chinese messages, including messages displayed by Fluidd. L replaces selected human-readable output strings with English. It is an optional usability improvement, **not a firmware bug fix, performance optimization or complete translation**. It does not modify the touchscreen, firmware binaries, G-code parameters, communication protocols, heater/motion logic or safety checks.

| Stage | Reviewed helper | Scope |
|---|---|---|
| L01 — Core | [0.1.2](qidi-q2-localization-0.1.2.py) | Nine replacements in six files, including SMART_STATUS, lighting, AI status, D-Bus and job logging |
| L02 — Extended | [0.2.1](qidi-q2-localization-0.2.1.py) | 31 additional replacement rules in ten Python files, including AI, motor, filament, PEI, D-Bus, print state and CloudPrint diagnostics |

Install L01 first; L02 is a separate extension. Some files overlap between the stages. Uninstall in reverse order. No persistent process, dependency installation or network download is performed by either helper.

## Exact compatibility and patch ordering

The scripts contain full-file SHA-256 allowlists and expected replacement counts, not a generic Chinese-to-English substitution. A different hash is a blocker. The helpers’ unchanged legacy "OEM" output identifies the audited base macro containing F04, not a pristine vendor macro or the entire installed firmware. Both the OEM-labelled and F15 macro variants contain F04. Other files are individually checked, and other firmware variants are not validated.

* L01 supports the audited base macro hash (contains F04) and the exact [F15](../z-offset/README.md) macro hash. If using F15, install F15 before L01. L01 does not touch gcode_move.py or verify the entire F15 pair; check F15 independently.
* **L02 requires L01 0.1.2 and the exact F13-patched probe.py** (SHA-256 `d4fc965febc015f59f48eaa310a4d60077868753bd2743f5de7cd333785ab6c7`). The captured source archive already contained this file. The stock probe.py hash is not accepted. Do not install a motion-related fix merely to obtain a cosmetic translation; L01 alone is an alternative. See [F13](../probe/README.md).
* Before changing or rolling back F13, roll back L02. Before changing or rolling back F15, roll back L02 (if present), then L01. The F13/F15 tools are themselves hash-bound. Installation of F15 over an already localized macro is not supported.
* L02 checks the L01 prerequisites and its own baseline. While L02 is applied, the standalone L01 check will reject overlapping modified files; use the L02 check instead. This is intentional.
* [F18](../pause/README.md) changes one PAUSE line in the macro, which L02 never modifies. L02 0.2.1 accepts an F18 macro for `check` and `rollback` only if reverting exactly the F18 hunk (one occurrence, no remaining original line) restores one of the two L01 macro hashes above. L02 can therefore be rolled back with F18 installed, and F13 after it, without touching F18. L02 `apply` and `dry-run` refuse an F18 macro: apply L02 before F18 or roll back F18 first. L01 0.1.2 is unchanged and refuses an F18 macro for every action, so an L01 rollback cannot overwrite F18; roll back F18 before L01 or F15.
* Other local modifications (including changes to these exact macros or probe code) may conflict. Never replace a manifest hash with an unreviewed digest or overwrite another patch to make the check pass.

Known macro hashes:

| Baseline | SHA-256 before L01 | SHA-256 after L01 |
|---|---|---|
| Audited base macro (contains F04) | `26e1971889b196095137bf2a30a7c4887c26c877cc32aa5e6465186805253314` | `8c0fdcdbe43066175cb15a377a89979e4e078533f5cad0f117bef102025ec53d` |
| F15 macro (contains F04) | `c3a70d58daab8a4eccf7bdd329a7b090d87c3dc16e344da7b0d78e25da12875c` | `5404de269649eabf07d8cc85a0c1aede9651171a327d1b9d713ee6479be23219` |

The audited macro baseline contains [F04](../../docs/04-adaptive-mesh.md); a true vendor macro has a different, unpublished hash and is rejected. Rolling back F18, L01 and F15 in the documented order returns the macro to `26e19…` (vendor state plus F04), not to the unmodified vendor macro. Complete macro rollback requires a separate verified pre-F04 backup or the exact matching macro from the SoC package; do not overwrite other changes or calibration. Do not apply F04 solely to satisfy this hash.

## Review and offline test

No full vendor source tree, binaries, private backups, configurations or raw device logs are distributed. Use your own matching private local source copies. The included helpers contain only the targeted old/new strings, hashes and original installer code. See [licensing](../../LICENSING.md); original project helpers are MIT-licensed to the extent of the project's rights; vendor and upstream material retain their applicable terms.

From a reviewed offline checkout, compare the scripts against these hashes (Core 0.1.2 and Extended 0.2.0 are the device-tested installers):

| Helper | SHA-256 |
|---|---|
| Core 0.1.2 | `0d39e2a21f7a4344bc1a0ae8d47c0bb00e74a44f0a91341a6404c0396d24e5e3` |
| Extended 0.2.0 (device-tested, superseded) | `6c4047e5e02d562f95023fc012174b782764771dbef187bd069d1f8cb597ae42` |
| Extended 0.2.1 | `4050cc704b0b923dda1175a72ff2b93c99ab7e93fb48903e5f4eb3bba1eb79c2` |

0.2.1 differs from 0.2.0 only in the macro variant check described above (F18 recognition). Manifest, replacement rules, backup directory (`/var/backups/qidi-q2-localization-0.2.0`) and write logic are unchanged, so 0.2.1 can check and roll back an installation made with 0.2.0. 0.2.0 remains available in the Git history (last present at commit 50b4d5a). 0.2.1 has been tested offline only; it has not run on a printer.

An optional local regression runner requires a private gzip tar archive containing the exact audited input files at their paths relative to /home/qidi, including the F13-patched probe.py and pre-F15 gcode_macro.cfg containing F04. It reads only named members, constructs temporary trees and reconstructs the known F15 macro variant. It does not contain or redistribute vendor code.

```sh
python3 -I -B patches/localization/test_offline.py /path/to/private-source.tar.gz
```

Run it as a non-root user on an offline Linux machine. The root check is mocked only in temporary test trees. The offline checks exercised both macro variants, read-only preview, original and output hashes, backups, exact cache removal, repeat apply/rollback, mismatch/corrupt-backup refusal, simulated write failure and complete two-stage rollback. The same runner passed on Python 3.12 with 0.2.0; Python 3.9 parsing also passed, and the original scripts ran on the audit printer. The runner now also applies the F18 hunk to the L01 macro of each variant and checks that L02 0.2.1 `check` and `rollback` keep F18 byte-exact, while L02 `apply`/`dry-run` and L01 `rollback` refuse. This extended runner has not yet been run: the private archive was not available for this revision. The public synthetic tests in `tests/test_f18_decoupling.py` cover the same logic. It does not verify physical behavior or runtime dependencies.

## Controlled installation on a printer

Read [AGENTS.md](../../AGENTS.md) and [maintenance precautions](../README.md) first. Work step by step with operator approval for each change. Verify the actual firmware version, hardware and recovery route; retain existing calibration. Use a protected, root-owned reviewed copy of the scripts. Do not execute a download directly as root.

The localization helpers are not the repository's interactive shell wrappers. They have explicit positional actions (check, dry-run, apply, rollback). They enforce root and stopped Klipper/Moonraker on the normal /home/qidi target for writes but **do not check whether the machine is cold/idle**. Alternate roots are for offline testing only, not a way to bypass the service guard. An operator must run the separate [read-only idle preflight](../../tools/check_idle.py) while both services are still running, verify no active/paused print, movement or queued commands, take exclusive physical control and prevent new jobs throughout maintenance. All reported heaters must be off and cool. Do not bypass a failed preflight.

1. With services running, independently verify readiness and the exact affected files. On the printer, from the protected checkout, run the selected helper with check and then dry-run (no changes).

   ```sh
   python3 -I -B patches/localization/qidi-q2-localization-0.1.2.py check
   python3 -I -B patches/localization/qidi-q2-localization-0.1.2.py dry-run
   ```

   For L02 substitute qidi-q2-localization-0.2.1.py, only after L01 is installed and the F13 baseline is verified. Review every proposed replacement; ignore no errors. Ensure the actual Klipper/Moonraker interpreter accepts the changed source. Back up exact affected originals, metadata, service states and required configuration and calibration privately on and off the device; verify checksums and a restoration path before stopping anything. The helper also keeps local backups, but these are not off-device backups.

2. Recheck idle/cold status using the reviewed preflight, obtain specific operator approval, then stop both services and verify they are inactive and have exited. Keep exclusive control.

   ```sh
   systemctl stop moonraker klipper
   systemctl is-active moonraker klipper
   ```

3. Only while safely stopped, use the reviewed script for the selected stage with apply and then check, individually.

   ```sh
   python3 -I -B patches/localization/qidi-q2-localization-0.1.2.py apply
   python3 -I -B patches/localization/qidi-q2-localization-0.1.2.py check
   ```

   For L02 use its own script instead. Require every target to report patched with a verified backup. The helpers save and verify the baseline, replace each file atomically, retain owner/mode, invalidate the affected default module bytecode caches and verify output hashes. Atomicity is per file, not across the whole operation; abrupt interruption and power loss are not proven recoverable. A normal Python error triggers best-effort recovery. Unexpected output is a blocker.

4. Only after successful verification and with separate approval, start both services, verify Klipper ready through Moonraker/Fluidd, inspect current logs and check that normal functions remain available. A supervised ordinary print is a separate test, not part of installation. Do not trigger faults, artificial offsets or heater limits to exercise messages.

   ```sh
   systemctl start klipper moonraker
   systemctl is-active klipper moonraker
   ```

Default local backups: L01 audited base macro variant (contains F04) /var/backups/qidi-q2-localization-0.1.0; L01 F15 macro variant /var/backups/qidi-q2-localization-f15; L02 /var/backups/qidi-q2-localization-0.2.0. Keep them private and do not delete, overwrite or swap them.

## Rollback

With fresh idle/cold checks, exclusive control and explicit approval, stop both services as above and verify all needed backups against their original baseline. Use rollback with L02 first (if applied), then only if desired L01. L02 rollback also works with F18 installed; L01 rollback requires F18 to be rolled back first. Check each resulting state; a hash mismatch or incomplete recovery means stop and investigate, not force the next stage. L02 rollback restores the L01-era files including the existing F13 probe patch. L01 rollback restores the pre-localization macro (including F15 if present).

Never use rollback to overwrite a locally modified or updated file. Restart only after verification and check readiness before allowing any print or motion.

## Device evidence and limits

On the audited Q2 with F13 and F15, both stages were applied in sequence. L01 recognized the F15 macro variant. L02 reported ten changed files, eight removed bytecode caches, SHA-256 verification passed and all ten targets patched with verified backups. Both systemd services were active after restart. Klipper logs showed all three MCUs configured and English output, including:

```text
Loaded smart management for the case light
AI FOREIGN initialized: Enabled=0, Sensitivity=MEDIUM
AI NOODLE initialized: Enabled=0, Sensitivity=MEDIUM
SMART_STATUS Status updated: MODE=1, SCREEN=0, TIMELAPSE=1
[smart_output_pin caselight] Lighting sync: SCREEN=OFF, PRINT=standby, AI=0, TIMELAPSE=1 -> LIGHT=OFF
```

The 19 December follow-up reported L02 0.2.0 still installed (probe.py prefix `7592b271…`). L02 0.2.1 is published but has not been installed on this device.

This confirms startup and selected English messages, not a full print, AI detection, power-loss recovery, cloud/Box operation, or live rollback test. The captured startup still contained two Chinese diagnostics: weight-sensor configuration success (located in a compiled cs1237 module) and an unavailable serial port (origin not established). The missing serial interface is a real unresolved warning, not a translation failure. No compiled extension is modified. Help strings, API responses, exceptions, potentially machine-read recovery messages and Chinese comments remain deliberately outside the scope. Proprietary client parsing of changed log/console strings cannot be ruled out. No claims are made about improved print quality.
