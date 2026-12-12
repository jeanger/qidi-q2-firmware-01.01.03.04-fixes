#!/usr/bin/env python3
"""Validate the known staged Q2 firmware manifest; not proof of running version."""
import json
from pathlib import Path
import sys

MANIFEST = Path('/home/qidi/update/firmware_manifest.json')
PACKAGE = 'QD_Q2_SOC_01.01.03.04_20261123_Release_NA'


def validate_manifest(data):
    soc = data['SOC']
    if (soc['version'], soc['file'], soc['region']) != ('01.01.03.04', PACKAGE, 'NA'):
        raise ValueError('Only the observed NA package is supported; review other variants manually')


def main():
    try:
        validate_manifest(json.loads(MANIFEST.read_text()))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit(f'Refused: {exc}')
    print(f'Matching staged Q2 package: {PACKAGE}')
    print('Independently verify the installed version on the printer UI.')


if __name__ == '__main__':
    main()
