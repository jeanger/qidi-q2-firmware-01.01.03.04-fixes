#!/bin/bash
# F06: opt-in, boot-time disabling of unused remote access services.
set -Eeuo pipefail
trap 'rc=$?; echo "Aborted at line $LINENO (status $rc). If applying, inspect current state and backups before retrying." >&2; exit "$rc"' ERR
base="$(cd -- "$(dirname -- "$0")" && pwd)"
[[ $# -le 1 && ( $# -eq 0 || "$1" == "--apply" ) ]] || exit 2
python3 "$base/check_firmware.py"
units=(QIDILink-client.service xl2tpd.service openvpn.service strongswan-starter.service frpc.service)
declare -A states
for u in "${units[@]}"; do
    [[ "$(systemctl show -p LoadState --value "$u")" == loaded ]] || {
        echo "Missing expected unit $u; review manually" >&2; exit 1; }
    states[$u]="$(systemctl is-enabled "$u" 2>/dev/null || true)"
    case "${states[$u]}" in enabled|disabled) ;; *) echo "Unexpected state $u: ${states[$u]}" >&2; exit 1 ;; esac
    printf '%s %s %s\n' "$u" "${states[$u]}" "$(systemctl is-active "$u" || true)"
done
echo "Plan: disable these services for next boot; no live stop, mask or package removal."
echo "Cloud, VPN or remote support may stop working. This does not disable all MQTT/FRP paths."
[[ "${1:-}" == --apply ]] || exit 0
[[ $EUID -eq 0 ]]
echo "Confirm firmware UI, idle/cold printer, backups, local SSH and no dependence on these tunnels."
read -r -p "Type DISABLE-REMOTE to proceed: " answer
[[ "$answer" == DISABLE-REMOTE ]] || exit 1
python3 "$base/check_idle.py"
umask 077
backup="$(mktemp -d /root/q2-remote-backup.XXXXXXXX)"
for u in "${units[@]}"; do printf '%s %s\n' "$u" "${states[$u]}"; done > "$backup/enable-states.txt"
echo "Backup: $backup/enable-states.txt (copy off-device)"
for u in "${units[@]}"; do
    if [[ "$(systemctl is-enabled "$u" 2>/dev/null || true)" != "${states[$u]}" ]]; then
        echo "Service state changed since preview: $u; inspect $backup." >&2; exit 1
    fi
    if [[ "${states[$u]}" == enabled ]]; then systemctl disable "$u"; fi
done
for u in "${units[@]}"; do
    [[ "$(systemctl is-enabled "$u" 2>/dev/null || true)" == disabled ]] || {
        echo "Check $u manually; partial changes may remain. See backup." >&2; exit 1; }
done
echo "Staged only. Reboot manually; verify each service is disabled AND inactive."
echo "If xl2tpd is still active after reboot, investigate its SysV/other startup path."
echo "Rollback: re-enable only services recorded as enabled; reboot with local access."
