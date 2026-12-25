#!/usr/bin/env python3
"""Extract one Klipper identify dictionary from an authorized LOCAL MCU image.

No network, MCU access, flashing, or image modification. Keep output private.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import zlib

MAX_IMAGE = 2 * 1024 * 1024
MAX_DICT = 2 * 1024 * 1024


def candidates(image):
    for i in range(len(image) - 1):
        cmf, flg = image[i:i + 2]
        if cmf != 0x78 or ((cmf << 8) | flg) % 31:
            continue
        try:
            stream = zlib.decompressobj()
            raw = stream.decompress(image[i:], MAX_DICT + 1)
            if not stream.eof or len(raw) > MAX_DICT:
                continue
            data = json.loads(raw)
        except (zlib.error, ValueError, UnicodeError, RecursionError):
            continue
        if (isinstance(data, dict) and isinstance(data.get('version'), str)
                and all(isinstance(data.get(key), dict) for key in
                        ('commands', 'responses', 'config', 'enumerations'))
                and data['commands'] and data['responses']):
            yield raw, data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--expected-version', required=True)
    args = parser.parse_args()
    with args.image.open('rb') as src:
        image = src.read(MAX_IMAGE + 1)
    if len(image) > MAX_IMAGE:
        parser.error('Input exceeds the supported application-image size')
    found = list(candidates(image))
    if len(found) != 1:
        parser.error(f'Expected one structurally valid dictionary, found {len(found)}')
    raw, data = found[0]
    if data['version'] != args.expected_version:
        parser.error('Dictionary version does not match expected version')
    fd = os.open(args.output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, 'wb') as dest:
        dest.write(raw)
    print('image SHA-256:', hashlib.sha256(image).hexdigest())
    print('dictionary SHA-256:', hashlib.sha256(raw).hexdigest())
    print('dictionary version:', data['version'])
    print('Saved locally. Do not publish the dictionary content.')


if __name__ == '__main__':
    main()
