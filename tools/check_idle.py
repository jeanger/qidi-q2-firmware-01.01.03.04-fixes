#!/usr/bin/env python3
"""Read-only preflight for a cold, inactive printer; not a safety interlock."""
import json
import math
import sys
from urllib.parse import urlencode
from urllib.request import build_opener, ProxyHandler

MAX_TEMP_C = 45.0
BASE = 'http://127.0.0.1:7125/printer/objects/query?'


def heater_names(status):
    names = status['heaters']['available_heaters']
    if not isinstance(names, list) or not all(isinstance(n, str) and n for n in names):
        raise ValueError('Invalid heater list')
    if len(set(names)) != len(names) or not {'extruder', 'heater_bed', 'heater_generic chamber'} <= set(names):
        raise ValueError('Missing or duplicate required heaters')
    return names


def validate_status(status, expected_heaters):
    if set(heater_names(status)) != set(expected_heaters):
        raise ValueError('Heater list changed during query')
    if status['webhooks']['state'] != 'ready':
        raise ValueError('Klipper not ready')
    if status['print_stats']['state'] not in ('standby', 'complete', 'cancelled'):
        raise ValueError('Print not finished')
    if status['idle_timeout']['state'] not in ('Idle', 'Ready'):
        raise ValueError('Motion or printing may be active')
    if status['virtual_sdcard']['is_active'] is not False:
        raise ValueError('Virtual SD printing active or unknown')
    for name in expected_heaters:
        reading = status[name]
        for field in ('temperature', 'target'):
            value = reading[field]
            if type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError(f'Invalid {name} {field}')
        if reading['target'] != 0 or not 0 <= reading['temperature'] <= MAX_TEMP_C:
            raise ValueError(f'{name} not off and cool')


def query(fields):
    opener = build_opener(ProxyHandler({}))
    with opener.open(BASE + urlencode(fields), timeout=5) as response:
        raw = response.read(1000001)
    if len(raw) > 1000000:
        raise ValueError('Unexpected response size')
    return json.loads(raw)['result']['status']


def main():
    try:
        names = heater_names(query({'heaters': 'available_heaters'}))
        fields = {'heaters': 'available_heaters', 'webhooks': 'state',
                  'print_stats': 'state', 'idle_timeout': 'state',
                  'virtual_sdcard': 'is_active'}
        if any(name in fields for name in names):
            raise ValueError('Unexpected heater name')
        fields.update({name: 'temperature,target' for name in names})
        validate_status(query(fields), names)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit(f'Refused: idle/cold preflight failed: {exc}')
    print('Snapshot: Klipper ready, no active print, all reported heaters off and <=45 C.')
    print('Prevent new jobs or manual movement during maintenance; this is not an interlock.')


if __name__ == '__main__':
    main()
