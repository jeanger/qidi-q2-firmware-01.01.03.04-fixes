#!/usr/bin/env python3
"""Check the staged firmware manifest; this does not prove the running version."""
import json
from pathlib import Path
import sys

manifest = Path("/home/qidi/update/firmware_manifest.json")
try:
    soc = json.loads(manifest.read_text())["SOC"]
    if soc["version"] != "01.01.03.04" or not soc["file"].startswith("QD_Q2_SOC_"):
        raise ValueError("Unexpected Q2 firmware package")
except (OSError, ValueError, KeyError, TypeError) as exc:
    sys.exit(f"Refused: {exc}")
print("Matching staged Q2 package: 01.01.03.04")
print("Independently verify the installed version on the printer UI.")
