# Technical review — 2026-12-12

The public repository at commit 0f4b70c31533e72ebd8ae31c1ad4ae68f5dce57b was reviewed against the captured SSH output and the referenced upstream Klipper fix and QIDI community issues.

## Changes from review

- Limit the staged-manifest check to the observed NA package; it cannot establish the running firmware version.
- Require explicit operator consent and a read-only cold/idle status check before host changes. It fails on missing state, active printing, hot/targeted heaters or unavailable API. It does not prevent concurrent jobs.
- Strengthen patch anchors: exact G29 adaptive branch and save sequence; Python AST identifies PrinterConfig.cmd_SAVE_CONFIG_QD and the expected final rename/sync/error block. Preserve original line endings and provide original/proposed SHA-256 values.
- Require the observed NumPy startup failure before disabling the AI service; preserve service-state backup and verify inactive/disabled after stopping.
- Require Rockchip exit status 100 and check disabled state before committing the new fstab. Preserve local backups and the vendor's original fsck pass policy.
- Improve error diagnostics and verification of staged service changes. No automatic reboot, live root remount, live Ethernet reset or MCU flash.
- Explicitly distinguish independent community reports, observations on the audited printer, synthetic tests and unverified assumptions. In particular, the native mesh change may omit front-edge purge paths. The original KAMP procedure may be intentional.

## Offline validation (historical review at commit `0f4b70c`)

The Python generator and preflight checks were run locally against synthetic fixtures: 22 unit tests passed. The five tested Python files were compared against the uploaded Git blob identifiers and matched byte-for-byte. The updated generator also recognized and transformed the captured vendor G29 macro section and the 485-line original configfile.py reconstructed from the SSH diff; the resulting Python compiled successfully. The vendor source is not included in this repository.

The SAVE_CONFIG_QD tests use mocked I/O and verify that the target pending entry is cleared only on success, that unrelated pending entries remain, and that nonzero sync status preserves the pending entry. They are not a power-loss simulation or a proof of transaction durability.

To reproduce the offline checks:
```sh
bash tools/check_repo.sh
```

This checks Bash syntax and runs the Python unit tests, without applying any printer changes. The test suite targets Python 3.9 or newer. All seven shell files in this revision were checked with bash -n using local copies whose Git blob IDs match the published files. The Python source also passed parsing with the Python 3.9 grammar under Python 3.13 (not execution on Python 3.9). Relative Markdown file links across all 20 Markdown files were checked against the Git tree; no missing target files were found. Heading fragments and all external references were not exhaustively checked. These checks do not establish hardware or systemd runtime behavior.

## Remaining work

- Actual execution of the packaged shell helpers and exact preflight API queries on a physical Q2.
- Post-patch live SAVE_CONFIG_QD status verification, including persistence without manual restart.
- Purge-path, object-edge, multi-object and fallback checks for adaptive mesh.
- Power-loss recovery, wired Ethernet, USB ADB, camera/timelapse and eMMC restore tests.
- Raw accelerometer captures and calibration spectra subsequently published; full read-back reports remain outstanding.
- Preserve the repository license and upstream obligations documented in [LICENSING.md](../LICENSING.md).

No change to the printer was made during this repository review. See [validation](validation.md).

## Localization follow-up — 2026-12-18

The [L01/L02 helpers](../patches/localization/README.md) were published with the exact script hashes used on the audited printer. Offline regression against the private source archive passed for the known audited base and F15 macro baselines (both contain F04; the helpers retain the legacy OEM label), with F13 already present in probe.py; both-stage rollback, hash/backup rejection, write-failure recovery and cache handling were checked. No vendor archive is distributed. The existing repository check ran on local copies of the unchanged shell/Python test files: 25 tests collected, 24 passed, one macro rendering test skipped because Jinja2 was unavailable. The new helper and runner also parsed with Python 3.9 grammar under Python 3.12. On-device startup and selected English messages were observed; complete print, live rollback and proprietary client behavior remain unverified.
