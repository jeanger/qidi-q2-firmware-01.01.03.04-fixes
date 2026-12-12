#!/bin/bash
# F06: preserve USB gadget configuration; disable the TCP ADB listener at next boot.
set -Eeuo pipefail
trap 'rc=$?; echo "Aborted at line $LINENO (status $rc). If applying, inspect current state and backups before retrying." >&2; exit "$rc"' ERR
base="$(cd -- "$(dirname -- "$0")" && pwd)"
[[ $# -le 1 && ( $# -eq 0 || "$1" == "--apply" ) ]] || exit 2
python3 "$base/check_firmware.py"
dest=/etc/profile.d/zz-q2-adb-local.sh
grep -Eq '^[[:space:]]*export ADB_TCP_PORT=5555[[:space:]]*$' /etc/profile.d/adbd.sh
grep -Eq '^[[:space:]]*\.[[:space:]]+/etc/profile' /usr/bin/usbdevice
[[ ! -e "$dest" && ! -L "$dest" ]] || { echo "Existing override; review manually."; exit 1; }
echo "Plan: create $dest with export ADB_TCP_PORT=-1; leave USB_FUNCS unchanged."
echo "Effective after reboot; no USB restart. Verify an independent SSH access path."
[[ "${1:-}" == --apply ]] || exit 0
[[ $EUID -eq 0 ]]
echo "Confirm firmware UI, cold/idle printer, off-device backups and independent access."
read -r -p "Type DISABLE-TCP-ADB to proceed: " answer
[[ "$answer" == DISABLE-TCP-ADB ]] || exit 1
python3 "$base/check_idle.py"
umask 022
(set -o noclobber; printf '%s\n' 'export ADB_TCP_PORT=-1' > "$dest")
chmod 0644 "$dest"
echo "After a manual reboot: ss -ltnp | grep -E ':5555|:5037' || true"
echo "TCP 5555 should be absent; loopback 5037 may remain. USB ADB is untested."
echo "Rollback: remove only $dest if unchanged, reboot."
