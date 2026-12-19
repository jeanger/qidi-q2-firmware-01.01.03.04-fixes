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

## Follow-up evidence (19 December 2026)

The operator reported that the failed startup script begins with `#!/bin/bash -e`. In the observed package-installation failure, execution therefore exits before the later dummy video-device, libv4l2 symlink and `hwclock --systohc` operations. Disabling the service does not skip those operations relative to that failing execution; this is not evidence that they are unnecessary on a successful first boot.

The reported `/proc/fs/ext4/mmcblk0p6/options` snapshot included `delalloc`, `auto_da_alloc`, `data=ordered`, `commit=5`, `barrier` and `errors=continue`. The current (not rotated) klippy.log contained zero matches for "Timer too close" or "Missed scheduling". This is only a limited log observation, not proof of no I/O stalls or scheduling interference.

## Configuration durability

The [upstream Klipper SAVE_CONFIG implementation at 9ef7a5b](https://github.com/Klipper3d/klipper/blob/9ef7a5b/klippy/configfile.py#L389-L397) closes a temporary file, renames the main configuration to a backup, then renames the temporary file to the main name, with no explicit fsync. The audit reports that the QIDI normal SAVE_CONFIG (including Fluidd Save Config & Restart) follows this sequence, whereas SAVE_CONFIG_QD calls sync afterward (see [F05](05-save-config.md)).

With async/delalloc, the second rename is into a now-absent destination, rather than replacing an existing file; the ext4 auto_da_alloc replace-via-rename heuristic cannot be relied on here. A sudden loss of power can leave an empty or missing primary configuration. The audit's roughly 30-second exposure estimate refers to ordinary delayed writeback, not a measured or guaranteed upper bound; commit=5 is not a file-data durability guarantee. No loss was reproduced on hardware.

An optional [systemd path/service template](../patches/host/network-filesystem.md#optional-configuration-writeback-mitigation-f03--audit-a-04) requests filesystem writeback after a two-second delay. It may reduce exposure, but does not close the rename window, guarantee that every event triggers a separate flush, or guarantee persistence within two seconds. A proper source-level durability correction would require fsync of the written file and appropriate directory metadata ordering; no such configfile.py change is implemented here. On 19 December 2026, the operator reported a test-file trigger and two normal SAVE_CONFIG triggers (temporary mesh profile saved and then removed). The separate SAVE_CONFIG_QD trigger, reboot persistence and power-loss behavior remain unverified. The measured timestamps establish execution, not save-to-sync latency or durability. A manual sync after saving, with successful completion before normal shutdown, remains an additional precaution.
