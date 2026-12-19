# Optional filesystem and network workarounds

The commands below are for stock Q2 01.01.03.04 only. They are separate, preview-first helpers; they have not been tested end-to-end on a physical printer. Do not execute a remote script directly from the Internet. Clone/download the repository, inspect the scripts and confirm the installed firmware on the UI. The manifest check is necessary but not sufficient. Use a cold idle printer and verified off-device backups; maintain a separate local recovery/access path. Nothing here automatically reboots the printer.

| Operation | Preview command |
|---|---|
| Failed Rockchip first-boot / root mount | `bash tools/rockchip_filesystem.sh` |
| Disable TCP ADB | `bash tools/disable_network_adb.sh` |
| Disable unused VPN / remote services | `bash tools/disable_remote_services.sh` |
| Stable Ethernet MAC | `bash tools/set_ethernet_mac.sh` |
| Limit journald | `bash tools/install_host_dropin.sh journald` |

Append `--apply` to the chosen command as root only after reviewing its output. Each requests explicit confirmation and checks the local Moonraker status immediately before changes. This requires Klipper ready, inactive print/motion and all reported heaters off and <=45 C (including extruder, bed and chamber). Missing status data causes refusal. Prevent new jobs and manual motion throughout maintenance; the check is not a safety interlock. Run one at a time; make a backup before each operation and verify after a planned cold reboot. Do not blindly retry after a partial failure. Copy the helper-generated backups off-device privately; they may contain identifiers.

## Rockchip and ext4

The helper deliberately targets the observed failed service (exit status 100) and known defective script anchors. It refuses to modify an existing root fstab entry, non-ext4 root or unexpected device. It derives the full PARTUUID from the actual root partition; it never hardcodes the audited printer's ID. The candidate fstab is verified before installation. It preserves the original 0/0 check policy (findmnt may emit a pass-number recommendation). It stages async/noatime without a live remount; the script does not change ext4 journal features or barrier settings. Copy the original fstab and service state off-device. Rollback restores the original fstab and prior service enable state, then reboots.

**Power-loss recovery is not validated.** An async filesystem can lose recent writes during sudden power loss; no claim of equivalent crash durability is made. Do not apply if this tradeoff is unacceptable. Full eMMC recovery is untested.

### Optional configuration writeback mitigation (F03 / audit A-04)

[The two systemd templates](config-sync/) watch the top-level configuration directory and request filesystem writeback after a two-second delay. See [F03](../../docs/03-rockchip.md#configuration-durability) for the source analysis. This is not a transactional SAVE_CONFIG fix, a replacement for off-device backups, or a prerequisite for F03.

`PathChanged` is non-recursive and triggers a oneshot service. The delay is intended to collect the temporary-file write and subsequent renames in one invocation; events can coalesce while the service is running, and a distinct invocation for every change is not guaranteed. `sync -f` flushes the filesystem containing the directory, not only its files. The nominal delay plus scheduling and writeback latency is an estimate, not a measured or guaranteed residual loss window. Changes such as SAVE_VARIABLE may also trigger the service during printing; F12 already fsyncs its own saved-variable data. The sync runs in a separate process, but storage contention and scheduling effects remain possible.

**Installation** (manual, not part of the drop-in installer): review both files and verify the actual configuration directory, systemd version and availability of `/bin/sleep` and `/bin/sync -f`. Confirm that neither unit exists (including overrides), keep verified off-device backups of configuration and any relevant unit state, and follow [AGENTS.md](../../AGENTS.md) and the [cold/idle preflight](../README.md). The template SHA-256 values are:

| File | SHA-256 |
|---|---|
| q2-config-sync.path | `d9553b691de8f18475da43afb4da5dc267367ac82b0ed2d6147e6b274463c6bc` |
| q2-config-sync.service | `dc532016e1b92a6438b00d36d7e72cc25a6d5569ad15d44ec428f3c411101325` |

From a protected, reviewed repository checkout on the printer, as root and only with exclusive cold/idle maintenance and explicit approval:

```sh
test ! -e /etc/systemd/system/q2-config-sync.service &&
test ! -L /etc/systemd/system/q2-config-sync.service &&
test ! -e /etc/systemd/system/q2-config-sync.path &&
test ! -L /etc/systemd/system/q2-config-sync.path &&
install -m 0644 patches/host/config-sync/q2-config-sync.service /etc/systemd/system/ &&
install -m 0644 patches/host/config-sync/q2-config-sync.path /etc/systemd/system/ &&
systemctl daemon-reload &&
systemctl enable --now q2-config-sync.path
```

Verify the path is active (waiting). Record the service timestamp before a test; while still cold/idle, create and remove a new empty test file in the watched directory (do not overwrite an existing file). For example, after recording the initial timestamp and obtaining approval for the test:

```sh
testfile=$(mktemp /home/qidi/printer_data/config/.q2-sync-test.XXXXXX) &&
rm -- "$testfile"
```

Allow the service to complete and check for a new timestamp and zero exit status:

```sh
systemctl show q2-config-sync.service -p ExecMainStartTimestamp -p ExecMainStatus
systemctl status q2-config-sync.path q2-config-sync.service --no-pager
```

An inactive (dead) oneshot after successful completion is normal; status may return nonzero for the inactive service. Require the updated timestamp and successful exit, not a continuously running service.

On the audited Debian 11 / systemd 247.3-7+deb11u4 device, the manually installed path was active (waiting) from 14:06:45 on 19 December 2026. Creating and deleting `.q2-sync-test` triggered the service at 14:08:51; sync started at 14:08:53 and returned 0/SUCCESS. The operator reported that journalctl showed "No entries" despite service execution; do not rely solely on journal start/finish messages.

#### Device follow-up: normal SAVE_CONFIG (19 December 2026)

The operator subsequently tested normal SAVE_CONFIG twice on the same Debian 11 / systemd 247.3-7+deb11u4 device. Before the test, save_config_pending was false and no other unsaved changes were reported. The following is the recorded sequence, not a required installation step.

| Fluidd console sequence | ExecMainStartTimestamp (CET) | Reported result |
|---|---|---|
| `BED_MESH_PROFILE LOAD=kamp`, `BED_MESH_PROFILE SAVE=q2synctest`, `SAVE_CONFIG` | 14:25:08 | ExecMainStatus=0; printer.cfg contained `#*# [bed_mesh q2synctest]` at line 622. |
| `BED_MESH_PROFILE REMOVE=q2synctest`, `SAVE_CONFIG` | 14:26:22 | New sync timestamp; q2synctest no longer present in printer.cfg. A separate exit-status value for this run was not reported. |

This establishes triggering after both real SAVE_CONFIG runs, in addition to the earlier test-file trigger. Two additional dated `printer-<date>.cfg` backups were created by SAVE_CONFIG; no movement, temperature or calibration changes were reported. The quoted timestamps are the start of sync after the two-second sleep, not the time of the configuration save or the completion of writeback. The elapsed time from saving to sync was not measured. A roughly two-second residual window remains a design estimate; scheduling and writeback latency are additional.

Use `systemctl show q2-config-sync.service -p ExecMainStartTimestamp -p ExecMainStatus` for verification because the service start/finish messages were not observed in the journal. Only normal SAVE_CONFIG was tested. The separate SAVE_CONFIG_QD path used by G29 during print startup itself calls sync; triggering the path unit there is expected but has not been separately observed. Reboot persistence remains unverified: after a separately approved normal reboot, `systemctl is-active q2-config-sync.path` should report `active`. Sustained printing/load impact and actual power-loss recovery remain untested; never induce power loss. A complete source-level fsync correction has not been implemented. The unit is a mitigation intended to reduce exposure, not a durability guarantee. For normal shutdown, a manual `sync` with successful completion remains an additional precaution.

**Rollback:** while cold/idle, compare both installed files with the reviewed templates; stop if they differ or have other owners/uses. Disable the path, let an in-flight sync finish, remove only these two newly installed files, reload systemd, and verify that the path is inactive and no longer enabled:

```sh
systemctl disable --now q2-config-sync.path
```

After confirming the service has finished, as root:

```sh
rm -- /etc/systemd/system/q2-config-sync.service /etc/systemd/system/q2-config-sync.path
systemctl daemon-reload
systemctl status q2-config-sync.path q2-config-sync.service --no-pager
```

The unit files should no longer load. Restore any pre-existing configuration from backup rather than deleting it. This rollback does not change F03 mount settings.

## ADB and remote services

ADB uses the vendor profile override and preserves USB gadget settings. After reboot check TCP 5555 is absent and review all listeners. USB ADB remains untested. The VPN helper disables the known units at boot, including frpc if previously enabled. It does not stop live services or delete configuration. Preserve the recorded original enable states for rollback. Check service inactivity as well as enable state after reboot; xl2tpd previously remained active despite disable --now. This is not a guarantee of cloud isolation; MQTT can still reconnect and other activation paths may exist. Router-level IPv4/IPv6 rules are independent.

## Ethernet MAC

The helper generates a random 40-bit suffix with prefix 02, making the address locally administered and unicast. The address is generated only once when applying and stored in a systemd .link file; dry-run shows an illustrative address. Optionally supply your own local unicast MAC using --mac. Check for collisions on the LAN, earlier matching .link policies, DHCP reservations and Wi-Fi/console fallback. The helper does not overwrite existing .link files or explicitly reset the live link. A later udev event or reboot can activate the policy. It retains private vendor UUID/MAC files. After reboot verify the effective address, service state and wired connectivity; wired validation on the audited printer is still outstanding.

## Journald

The existing drop-in limits persistent journal use to 64 MiB with 8 MiB files, and runtime journal use to 32 MiB with 4 MiB files. This is system logging, not ext4 journaling. No automatic vacuum is performed; existing application logs have independent retention. Verify with `journalctl --disk-usage`. Do not remove diagnostic logs before backing them up. See [host templates](README.md) for rollback.
