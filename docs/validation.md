# Validation, recovery and update policy

| Check | Status |
|---|---|
| Toolhead application read-back / unchanged bootloader | Recorded verified |
| Sampling before/after | Measured; raw captures not included |
| Recalibration | Completed |
| Adaptive 3×3 mesh | Two saved profiles verified |
| Cold boot / internal Voron Cube | Completed |
| QIDI Box initialization | Observed |
| AI service disabled | Verified; AI unavailable |
| Async/noatime after reboot | Verified |
| SAVE_CONFIG_QD patch | Next-print behavior unverified |
| Power-loss recovery | Untested |
| Wired Ethernet, USB ADB, full camera/timelapse regression | Untested |
| Sustained worst-case load | Untested |
| Full eMMC restore | Untested |

Keep off-device backups of original files, configs, service states, consistent Moonraker database, vendor package and verified toolhead snapshots. An application snapshot is not a full flash backup. Plan full eMMC imaging offline with a proven restore procedure. Never publish raw private backups.

Inspect diffs, retain ownership/mode, validate syntax, restart only idle/cold, and verify readiness. Review updates for relevant security/safety fixes; compare package contents before upgrading. Updates can replace patches and calibration. Do not blindly apply changes to another version.
