#!/bin/bash
# Offline syntax and unit tests only; no root or printer connection needed.
set -euo pipefail
cd "$(dirname "$0")/.."
for script in tools/*.sh; do
    printf 'Bash syntax: %s\n' "$script"
    bash -n "$script"
done
python3 -m unittest discover -s tests -v
