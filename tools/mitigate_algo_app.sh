#!/bin/bash
# F02: stop the failing service, not a repair of AI detection.
set -Eeuo pipefail
trap 'rc=$?; echo "Aborted at line $LINENO (status $rc). If applying, inspect current state and backups before retrying." >&2; exit "$rc"' ERR
[[ $# -le 1 && ( $# -eq 0 || "$1" == "--apply" ) ]] || exit 2
cd "$(dirname "$0")"
python3 check_firmware.py
systemctl show algo_app.service -p LoadState -p ActiveState -p UnitFileState -p NRestarts
if [[ "${1:-}" != "--apply" ]]; then
    echo "Preview: systemctl disable --now algo_app.service"
    echo "No changes made."
    exit 0
fi
[[ $EUID -eq 0 ]] || { echo "Root required"; exit 1; }
[[ "$(systemctl show -p LoadState --value algo_app.service)" == loaded ]]
[[ "$(systemctl is-enabled algo_app.service)" == enabled ]] || { echo "Unexpected initial enable state; inspect manually"; exit 1; }
[[ "$(systemctl show -p ExecMainStatus --value algo_app.service)" == 1 ]] || { echo "Expected observed startup failure; inspect manually." >&2; exit 1; }
log="$(journalctl -b -u algo_app.service -n 100 --no-pager)"
[[ "$log" == *"No module named 'numpy._core._multiarray_umath'"* ]] || { echo "Expected NumPy error not found; inspect manually." >&2; exit 1; }
echo "Verify the installed version, cold/idle printer, and off-device backup."
echo "This disables AI detection and may affect camera or timelapse."
read -r -p "Type DISABLE-AI to proceed: " answer
[[ "$answer" == DISABLE-AI ]] || exit 1
python3 ./check_idle.py
umask 077
backup="$(mktemp -d /root/q2-ai-backup.XXXXXXXX)"
systemctl show algo_app.service -p ActiveState -p UnitFileState -p ExecMainStatus > "$backup/state.txt"
systemctl cat algo_app.service > "$backup/unit.txt"
echo "Backup: $backup (copy off-device)"
systemctl disable algo_app.service
systemctl stop algo_app.service
[[ "$(systemctl is-enabled algo_app.service 2>/dev/null || true)" == disabled ]]
[[ "$(systemctl show -p ActiveState --value algo_app.service)" == inactive ]]
systemctl show algo_app.service -p ActiveState -p SubState -p UnitFileState
echo "Rollback: systemctl enable algo_app.service; reboot while idle. The original startup failure may recur."
