#!/bin/bash
# Offline syntax and public fixture tests only; no root or printer connection needed.
set -euo pipefail
cd "$(dirname "$0")/.."
for dependency in python3 node patch; do
    if ! command -v "$dependency" >/dev/null 2>&1; then
        printf 'Missing %s. Install it on the offline test computer, not the printer.\n' "$dependency" >&2
        exit 1
    fi
done
for script in tools/*.sh; do
    printf 'Bash syntax: %s\n' "$script"
    bash -n "$script"
done
printf '\n=== Python public fixture tests ===\n'
python3 -m unittest discover -s tests -v
printf '\n=== F17 JavaScript syntax and public fixture tests ===\n'
node --check patches/fluidd/q2-box.js
node patches/fluidd/test.cjs
printf '\nPublic offline checks completed. Check the output for skipped Python tests.\n'
printf 'Private-source tests (see individual patch READMEs) and physical printer tests are not included.\n'
