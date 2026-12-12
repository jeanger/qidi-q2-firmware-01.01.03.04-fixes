# F03 — Rockchip first-boot script and root mount

The generic /etc/init.d/rockchip.sh assigns CHIPNAME="rk3208" in the RK3308 branch, remounts / with sync, attempts a Mali package installation and only later creates /usr/local/first_boot_flag. The service failed with apt status 100; the flag was absent and the filesystem remained synchronously mounted. Exact causality of all package errors requires a clean-unit test.

Local workaround: disabled rockchip.service, remounted async and persisted noatime through /etc/fstab using the unit's own full PARTUUID. Reboot verified rw,noatime. No filesystem barriers were disabled.

Informal 60-second host block-device comparison (sync before/after each interval):

| Mode | Completed writes | KiB written | Write time (ms) | Flushes |
|---|---:|---:|---:|---:|
| sync | 461 | 6036 | 1098 | 115 |
| async | 162 | 3512 | 965 | 7 |

Workloads were not strictly controlled. Host metrics are not physical NAND writes or a lifetime estimate.

Read-only checks: systemctl status rockchip.service; findmnt -no SOURCE,FSTYPE,OPTIONS /; inspect first_boot_flag and local PARTUUID. Rollback requires original fstab, mount options and service state. **Power-loss recovery after this change is untested.** Do not reuse another printer's partition identifier.
