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

## ADB and remote services

ADB uses the vendor profile override and preserves USB gadget settings. After reboot check TCP 5555 is absent and review all listeners. USB ADB remains untested. The VPN helper disables the known units at boot, including frpc if previously enabled. It does not stop live services or delete configuration. Preserve the recorded original enable states for rollback. Check service inactivity as well as enable state after reboot; xl2tpd previously remained active despite disable --now. This is not a guarantee of cloud isolation; MQTT can still reconnect and other activation paths may exist. Router-level IPv4/IPv6 rules are independent.

## Ethernet MAC

The helper generates a random 40-bit suffix with prefix 02, making the address locally administered and unicast. The address is generated only once when applying and stored in a systemd .link file; dry-run shows an illustrative address. Optionally supply your own local unicast MAC using --mac. Check for collisions on the LAN, earlier matching .link policies, DHCP reservations and Wi-Fi/console fallback. The helper does not overwrite existing .link files or explicitly reset the live link. A later udev event or reboot can activate the policy. It retains private vendor UUID/MAC files. After reboot verify the effective address, service state and wired connectivity; wired validation on the audited printer is still outstanding.

## Journald

The existing drop-in limits persistent journal use to 64 MiB with 8 MiB files, and runtime journal use to 32 MiB with 4 MiB files. This is system logging, not ext4 journaling. No automatic vacuum is performed; existing application logs have independent retention. Verify with `journalctl --disk-usage`. Do not remove diagnostic logs before backing them up. See [host templates](README.md) for rollback.
