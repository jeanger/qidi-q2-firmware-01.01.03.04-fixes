# F03 — Rockchip first-boot script and root mount

The generic /etc/init.d/rockchip.sh assigns CHIPNAME="rk3208" in the RK3308 branch, remounts / with sync, attempts a Mali package installation and only later creates /usr/local/first_boot_flag. The service failed with exit status 100 and logged `Unsupported file /libmali-**-x11*.deb given on commandline`; the flag was absent and the filesystem remained synchronously mounted. Exact causality of all package errors requires a clean-unit test.

Local workaround: disabled rockchip.service, remounted async and persisted noatime through /etc/fstab using the unit's own full PARTUUID. Reboot verified rw,noatime. The workaround does not modify ext4 journal features or barrier settings. Async mount semantics can increase exposure to recent unwritten data loss on sudden power interruption; no equivalent crash-durability claim is made.

Informal 60-second host block-device comparison (sync before/after each interval):

| Mode | Completed writes | KiB written | Write time (ms) | Flushes |
|---|---:|---:|---:|---:|
| sync | 461 | 6036 | 1098 | 115 |
| async | 162 | 3512 | 965 | 7 |

Workloads were not strictly controlled. Host metrics are not physical NAND writes or a lifetime estimate.

Read-only checks: systemctl status rockchip.service; findmnt -no SOURCE,FSTYPE,OPTIONS /; inspect first_boot_flag and local PARTUUID. Rollback requires original fstab, mount options and service state. **Power-loss recovery after this change is untested.** Do not reuse another printer's partition identifier.

The packaged helper only stages changes for a later manual reboot and requires the observed failed unit, exit status, partition layout and absence of an existing root fstab entry. Its execution path remains untested on the printer. See [installation and rollback](../patches/host/network-filesystem.md#rockchip-and-ext4).
