#!/usr/bin/env python3
"""Preview exact, version-specific local text patches; no printer access."""
import argparse
import difflib
from pathlib import Path

MESH_OLD = '        BED_MESH_CALIBRATE PROFILE=kamp\n'
MESH_NEW = ('        _BED_MESH_CALIBRATE PROFILE=kamp ADAPTIVE=1 ADAPTIVE_MARGIN=10\n'
            '        BED_MESH_PROFILE SAVE=kamp\n')
SAVE_OLD = '''            os.system("sync")
        except:
            msg = "Unable to write config file during SAVE_CONFIG_QD"
            logging.exception(msg)
            raise gcode.error(msg)'''
SAVE_NEW = '''            if os.system("sync") != 0:
                raise OSError("sync failed")
        except:
            msg = "Unable to write config file during SAVE_CONFIG_QD"
            logging.exception(msg)
            raise gcode.error(msg)

        # Local fix: clear pending status for persisted adaptive mesh.
        if isinstance(self.status_save_pending.get("bed_mesh kamp"), dict):
            pending = dict(self.status_save_pending)
            pending.pop("bed_mesh kamp", None)
            self.status_save_pending = pending
            self.save_config_pending = bool(pending)'''


def transform(kind, raw):
    crlf = b'\r\n' in raw
    if b'\r' in raw.replace(b'\r\n', b'') or (crlf and b'\n' in raw.replace(b'\r\n', b'')):
        raise ValueError('Mixed or unsupported line endings; refusing patch')
    source = raw.decode('utf-8').replace('\r\n', '\n')
    if kind == 'adaptive-mesh':
        old, new = MESH_OLD, MESH_NEW
        # Ensure the exact line belongs to the G29 macro, not another macro.
        import re
        sections = list(re.finditer(r'^\[[^\]\n]+\]\s*$', source, re.M))
        matches = [i for i, m in enumerate(sections) if m.group().strip().lower() == '[gcode_macro g29]']
        if len(matches) != 1:
            raise ValueError('Expected exactly one G29 macro section')
        i = matches[0]
        block = source[sections[i].start():sections[i+1].start() if i+1 < len(sections) else len(source)]
        if block.count(old) != 1:
            raise ValueError('Expected exact mesh call in G29')
    elif kind == 'save-config':
        old, new = SAVE_OLD, SAVE_NEW
        if source.count('    def cmd_SAVE_CONFIG_QD(self, gcmd):') != 1 or old not in source.split('    def cmd_SAVE_CONFIG_QD(self, gcmd):', 1)[1]:
            raise ValueError('Expected vendor SAVE_CONFIG_QD method')
    else:
        raise ValueError('Unknown patch')
    if source.count(old) != 1 or new in source:
        raise ValueError('Expected one unpatched anchor; refusing patch')
    result = source.replace(old, new, 1)
    if kind == 'save-config':
        compile(source, 'original configfile.py', 'exec')
        compile(result, 'patched configfile.py', 'exec')
    return result.replace('\n', '\r\n' if crlf else '\n').encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind', choices=['adaptive-mesh', 'save-config'])
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path, help='Create a new file, never overwrite')
    args = parser.parse_args()
    try:
        raw = args.source.read_bytes()
        result = transform(args.kind, raw)
        print(''.join(difflib.unified_diff(raw.decode().splitlines(True), result.decode().splitlines(True), fromfile='original', tofile='patched')), end='')
        if args.output:
            with args.output.open('xb') as f:
                f.write(result)
            print(f'Created {args.output}')
    except (OSError, ValueError, SyntaxError) as exc:
        parser.exit(1, f'Refused: {exc}\n')


if __name__ == '__main__':
    main()
