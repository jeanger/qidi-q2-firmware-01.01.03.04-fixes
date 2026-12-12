#!/bin/bash
# F03: bypass failed vendor first-boot service; stage root mount options.
# No live remount, fsck, journal changes or reboot.
set -Eeuo pipefail
trap 'rc=$?; echo "Aborted at line $LINENO (status $rc). If applying, inspect current state and backups before retrying." >&2; exit "$rc"' ERR
base="$(cd -- "$(dirname -- "$0")" && pwd)"
[[ $# -le 1 && ( $# -eq 0 || "$1" == "--apply" ) ]] || exit 2
python3 "$base/check_firmware.py"
[[ "$(findmnt -n -o FSTYPE /)" == ext4 ]]
dev="$(findmnt -n -o SOURCE /)"
[[ "$dev" == /dev/mmcblk0p6 && -b "$dev" ]]
grep -aq 'rk3308' /proc/device-tree/compatible
[[ -f /etc/fstab && ! -L /etc/fstab ]]
[[ -f /etc/init.d/rockchip.sh && ! -e /usr/local/first_boot_flag ]]
grep -Eq 'mount -o remount,sync /' /etc/init.d/rockchip.sh
grep -Fq 'CHIPNAME="rk3208"' /etc/init.d/rockchip.sh
if awk '!/^[[:space:]]*#/ && $2=="/" {found=1} END{exit !found}' /etc/fstab; then
    echo "Root entry already present; review manually." >&2; exit 1
fi
# blkid -s may require root on stock; use lsblk for the read-only preview.
partuuid="$(lsblk -dn -o PARTUUID "$dev")"
[[ "$partuuid" =~ ^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$ ]]
unit=rockchip.service
[[ "$(systemctl show -p LoadState --value "$unit")" == loaded ]]
[[ "$(systemctl show -p ExecMainStatus --value "$unit")" == 100 ]]
[[ "$(systemctl show -p ActiveState --value "$unit")" == failed ]] || {
    echo "Expected failed first-boot service; inspect manually." >&2; exit 1; }
enabled="$(systemctl is-enabled "$unit" 2>/dev/null || true)"
[[ "$enabled" == enabled ]] || { echo "Unexpected enable state: $enabled" >&2; exit 1; }
line="PARTUUID=$partuuid / ext4 defaults,async,noatime 0 0"
printf 'Plan: disable %s; append to /etc/fstab:\n%s\n' "$unit" "$line"
findmnt -no SOURCE,FSTYPE,OPTIONS /
echo "This script does not change ext4 journal features or barrier settings. Power-loss recovery untested."
[[ "${1:-}" == --apply ]] || exit 0
[[ $EUID -eq 0 ]]
echo "Verify firmware UI, idle/cold printer, full off-device recovery and current fstab."
read -r -p "Type STAGE-ROOT to proceed: " answer
[[ "$answer" == STAGE-ROOT ]] || exit 1
python3 "$base/check_idle.py"
umask 077
backup="$(mktemp -d /root/q2-rockchip-backup.XXXXXXXX)"
cp -a /etc/fstab "$backup/fstab.original"
printf '%s\n' "$enabled" > "$backup/rockchip.enabled"
systemctl cat "$unit" > "$backup/rockchip.unit.txt"
systemctl show "$unit" -p ActiveState -p UnitFileState > "$backup/rockchip.state"
echo "Backup: $backup (copy off-device)"
tmp="$(mktemp /etc/.fstab.q2.XXXXXXXX)"
trap 'rm -f -- "$tmp"' EXIT
cp --preserve=mode,ownership /etc/fstab "$tmp"
printf '\n%s\n' "$line" >> "$tmp"
findmnt --verify --verbose --tab-file "$tmp"
cmp -s /etc/fstab "$backup/fstab.original" || { echo "fstab changed concurrently" >&2; exit 1; }
systemctl disable "$unit"
if [[ "$(systemctl is-enabled "$unit" 2>/dev/null || true)" != disabled ]]; then
    echo "Disable not confirmed; inspect service state and $backup before retrying." >&2
    exit 1
fi
if ! mv -fT -- "$tmp" /etc/fstab; then
    systemctl enable "$unit" || true
    exit 1
fi
sync
echo "Staged only. Reboot manually while cold and idle."
echo "After reboot: findmnt -no SOURCE,FSTYPE,OPTIONS /; systemctl is-enabled rockchip.service"
echo "Rollback before reboot: cp -a '$backup/fstab.original' /etc/fstab; systemctl enable rockchip.service"
echo "For rollback after reboot restore the same files, then reboot with recovery access available."
