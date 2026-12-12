#!/bin/bash
# Optional host drop-ins. Preview by default; no service restart.
set -Eeuo pipefail
trap 'rc=$?; echo "Aborted at line $LINENO (status $rc). If applying, inspect current state and backups before retrying." >&2; exit "$rc"' ERR
base="$(cd -- "$(dirname -- "$0")/.." && pwd)"
case "${1:-}" in
    journald) rel="journald/90-q2-local.conf"; dest="/etc/systemd/journald.conf.d/90-q2-local.conf" ;;
    tuning-log) rel="qidi-tuning/90-q2-local.conf"; dest="/etc/systemd/system/qidi-tuning.service.d/90-q2-local.conf" ;;
    tuning-once) rel="qidi-tuning/91-q2-once.conf"; dest="/etc/systemd/system/qidi-tuning.service.d/91-q2-once.conf" ;;
    byid) rel="makerbase-byid/90-q2-local.conf"; dest="/etc/systemd/system/makerbase-byid.service.d/90-q2-local.conf" ;;
    *) echo "Usage: $0 {journald|tuning-log|tuning-once|byid} [--apply]" >&2; exit 2 ;;
esac
[[ $# -le 2 && ( -z "${2:-}" || "$2" == "--apply" ) ]] || exit 2
source_file="$base/patches/host/$rel"
[[ -f "$source_file" ]] || { echo "Missing template" >&2; exit 1; }
python3 "$base/tools/check_firmware.py"
printf 'Destination: %s\n' "$dest"
cat "$source_file"
if [[ -e "$dest" || -L "$dest" ]]; then
    echo "Refused: destination already exists; inspect manually." >&2
    exit 1
fi
if [[ "${2:-}" != "--apply" ]]; then
    echo "Preview only; no changes made."
    exit 0
fi
[[ $EUID -eq 0 ]] || { echo "Root required" >&2; exit 1; }
case "$1" in
    tuning-log|tuning-once)
        [[ "$(systemctl show -p LoadState --value qidi-tuning.service)" == loaded ]]
        [[ "$(systemctl show -p Type --value qidi-tuning.service)" == simple ]]
        systemctl cat qidi-tuning.service ;;
    byid)
        [[ "$(systemctl show -p LoadState --value makerbase-byid.service)" == loaded ]]
        [[ ! -e /root/mcu-id.sh ]]
        systemctl cat makerbase-byid.service | grep -F '/root/mcu-id.sh' ;;
esac
echo "Confirm firmware on UI, cold/idle printer, reviewed units and off-device backup."
read -r -p "Type INSTALL-DROPIN to proceed: " answer
[[ "$answer" == INSTALL-DROPIN ]] || exit 1
python3 "$base/tools/check_idle.py"
mkdir -p -- "$(dirname -- "$dest")"
umask 022
# noclobber prevents accidental replacement of an existing regular file.
(set -o noclobber; cat "$source_file" > "$dest")
chmod 0644 "$dest"
echo "Installed $dest; no services reloaded or restarted."
echo "Rollback: remove only this newly created file after comparing it with the template."
