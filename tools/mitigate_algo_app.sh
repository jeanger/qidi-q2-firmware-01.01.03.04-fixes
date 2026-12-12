#!/bin/bash
# F02: stop the failing service, not a repair of AI detection.
set -euo pipefail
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
echo "Verify the installed version, cold/idle printer, and off-device backup."
echo "This disables AI detection and may affect camera or timelapse."
read -r -p "Type DISABLE-AI to proceed: " answer
[[ "$answer" == DISABLE-AI ]] || exit 1
systemctl disable --now algo_app.service
systemctl show algo_app.service -p ActiveState -p SubState -p UnitFileState
echo "Rollback for the expected original enabled/running state: systemctl enable --now algo_app.service"
