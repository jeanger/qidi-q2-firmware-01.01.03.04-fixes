#!/bin/bash
# F06: generate one locally administered unicast MAC and persist it.
# Optional explicit address (locally administered unicast only).
set -Eeuo pipefail
trap 'rc=$?; echo "Aborted at line $LINENO (status $rc). If applying, inspect current state and backups before retrying." >&2; exit "$rc"' ERR
base="$(cd -- "$(dirname -- "$0")" && pwd)"
apply=no
mac=""
while [[ $# -gt 0 ]]; do
    case "$1" in
        --apply) [[ "$apply" == no ]] || exit 2; apply=yes; shift ;;
        --mac) [[ $# -ge 2 && -z "$mac" ]] || exit 2; mac="$2"; shift 2 ;;
        *) echo "Usage: $0 [--mac XX:XX:XX:XX:XX:XX] [--apply]" >&2; exit 2 ;;
    esac
done
python3 "$base/check_firmware.py"
[[ -d /sys/class/net/eth0 ]]
unit=makerbase-mac.service
[[ "$(systemctl show -p LoadState --value "$unit")" == loaded ]]
systemctl cat "$unit" | grep -F '/root/.set_mac.sh'
enabled="$(systemctl is-enabled "$unit" 2>/dev/null || true)"
[[ "$enabled" == enabled ]] || { echo "Unexpected initial state: $enabled"; exit 1; }
dest=/etc/systemd/network/10-q2-eth0.link
[[ ! -e "$dest" && ! -L "$dest" ]] || { echo "Existing link policy; review manually."; exit 1; }
# Use an example in dry-run; generate the actual unique candidate only on apply.
if [[ -z "$mac" ]]; then
    if [[ "$apply" == yes ]]; then
        mac="$(python3 -c 'import secrets; print("02:" + ":".join(f"{b:02x}" for b in secrets.token_bytes(5)))')"
    else
        mac=02:51:49:44:49:02
        echo "Example only: a new random local address will be generated on apply."
    fi
fi
mac="$(python3 - "$mac" <<'PY'
import re, sys
s = sys.argv[1].lower()
if not re.fullmatch(r"[0-9a-f]{2}(:[0-9a-f]{2}){5}", s) or int(s[:2], 16) & 3 != 2:
    sys.exit("Refused: MAC must be locally administered and unicast")
print(s)
PY
)"
for addr in /sys/class/net/*/address; do
    if [[ "$addr" != /sys/class/net/eth0/address && "$(cat "$addr")" == "$mac" ]]; then
        echo "Address matches another local interface" >&2; exit 1
    fi
done
echo "Plan: disable makerbase-mac at boot, create $dest:"
printf '[Match]\nOriginalName=eth0\n\n[Link]\nMACAddressPolicy=none\nMACAddress=%s\n' "$mac"
echo "No live link changes. Review all earlier .link files and DHCP reservation."
[[ "$apply" == yes ]] || exit 0
[[ $EUID -eq 0 ]]
echo "Check address uniqueness on LAN, firmware UI, idle/cold printer, off-device backup and Wi-Fi/console access."
read -r -p "Type STAGE-MAC to proceed: " answer
[[ "$answer" == STAGE-MAC ]] || exit 1
python3 "$base/check_idle.py"
umask 077
backup="$(mktemp -d /root/q2-mac-backup.XXXXXXXX)"
cat /sys/class/net/eth0/address > "$backup/original-mac.txt"
printf '%s\n' "$enabled" > "$backup/makerbase-mac.enabled"
for f in /root/uuid /root/.mac_addr; do [[ ! -f "$f" ]] || cp -a "$f" "$backup/"; done
echo "Private backup: $backup (do not publish)"
mkdir -p /etc/systemd/network
umask 022
(set -o noclobber; printf '[Match]\nOriginalName=eth0\n\n[Link]\nMACAddressPolicy=none\nMACAddress=%s\n' "$mac" > "$dest")
chmod 0644 "$dest"
if ! systemctl disable "$unit" || [[ "$(systemctl is-enabled "$unit" 2>/dev/null || true)" != disabled ]]; then
    echo "Disable failed; remove newly created $dest and inspect service state." >&2; exit 1
fi
echo "Staged only. Reboot manually; verify ip link show eth0 and the service status."
echo "Rollback: remove only $dest if unchanged; enable makerbase-mac.service; reboot."
