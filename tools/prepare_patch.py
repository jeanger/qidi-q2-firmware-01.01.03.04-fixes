#!/usr/bin/env python3
"""Preview exact, version-specific local text patches; no printer access."""
import argparse
import ast
import difflib
import hashlib
import re
from pathlib import Path

MESH_OLD = '        BED_MESH_CALIBRATE PROFILE=kamp\n'
MESH_NEW = ('        _BED_MESH_CALIBRATE PROFILE=kamp ADAPTIVE=1 ADAPTIVE_MARGIN=10\n'
            '        BED_MESH_PROFILE SAVE=kamp\n')
MESH_BEFORE = '    {% if k|int==1 %}\n        G28\n'
MESH_AFTER = ("        SAVE_VARIABLE VARIABLE=profile_name VALUE='\"kamp\"'\n"
              '        G4 P5000\n        SAVE_CONFIG_QD\n')
SAVE_BEFORE = ('            os.rename(cfgname, backup_name)\n'
               '            os.rename(temp_name, cfgname)\n')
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


# F20 v0.1.1: only the operator-reported F04 + F15 + L01 0.1.2 + F18 baseline.
PURGE_INPUT_SHA256 = '9561860cb2833583f2bb945d2fbee57bf9bf1e4baa1cd5df45dc259020c3936c'
PURGE_OLD = '    G1 E80 F300\n'
PURGE_NEW = "    G1 E{40 if params.REDUCED_PURGE|default('0') == '1' else 80} F300\n"
PURGE_CALL_OLD = '    CLEAR_NOZZLE HOTEND={hotendtemp}\n'
PURGE_CALL_NEW = '    CLEAR_NOZZLE HOTEND={hotendtemp} REDUCED_PURGE=1\n'


def reduced_startup_purge(source):
    sections = list(re.finditer(r'^\[[^\]\n]+\][ \t]*$', source, re.M))
    edits = []
    for name, old, new, context in (
        ('CLEAR_NOZZLE', PURGE_OLD, PURGE_NEW,
         '    G92 E0\n    G1 E5 F80\n    G92 E0\n' + PURGE_OLD
         + '    G92 E0\n    G1 E-2 F200\n'),
        ('PRINT_START', PURGE_CALL_OLD, PURGE_CALL_NEW,
         '    SET_PRINT_SUB_STATUS SUB_STATUS=clear_nozzle\n' + PURGE_CALL_OLD),
    ):
        matches = [i for i, m in enumerate(sections)
                   if m.group().strip().lower() == f'[gcode_macro {name.lower()}]']
        if len(matches) != 1:
            raise ValueError(f'Expected exactly one {name} macro section')
        i = matches[0]
        start = sections[i].start()
        end = sections[i+1].start() if i+1 < len(sections) else len(source)
        block = source[start:end]
        if block.count(context) != 1 or block.count(old) != 1 or 'REDUCED_PURGE' in block:
            raise ValueError(f'Unexpected {name} purge context; refusing patch')
        edits.append((start, end, block.replace(old, new, 1)))
    for start, end, block in sorted(edits, reverse=True):
        source = source[:start] + block + source[end:]
    return source


def transform(kind, raw):
    if kind == 'reduced-startup-purge':
        if hashlib.sha256(raw).hexdigest() != PURGE_INPUT_SHA256:
            raise ValueError('F20 requires the exact audited input SHA-256')
        if b'\r' in raw.replace(b'\r\n', b''):
            raise ValueError('Unsupported bare CR; refusing patch')
        # Match against LF text, then restore each original line terminator.
        # The candidate changes two line bodies, never their endings.
        source = raw.decode('utf-8')
        original = source.split('\n')
        normalized = source.replace('\r\n', '\n').split('\n')
        result = reduced_startup_purge('\n'.join(normalized)).split('\n')
        if len(result) != len(original) or sum(a != b for a, b in zip(normalized, result)) != 2:
            raise ValueError('Expected exactly two changed lines; refusing patch')
        return '\n'.join(new + ('\r' if old.endswith('\r') else '')
                         for old, new in zip(original, result)).encode('utf-8')
    crlf = b'\r\n' in raw
    if b'\r' in raw.replace(b'\r\n', b'') or (crlf and b'\n' in raw.replace(b'\r\n', b'')):
        raise ValueError('Mixed or unsupported line endings; refusing patch')
    source = raw.decode('utf-8').replace('\r\n', '\n')
    if kind == 'adaptive-mesh':
        old, new = MESH_OLD, MESH_NEW
        sections = list(re.finditer(r'^\[[^\]\n]+\][ \t]*$', source, re.M))
        matches = [i for i, m in enumerate(sections) if m.group().strip().lower() == '[gcode_macro g29]']
        if len(matches) != 1:
            raise ValueError('Expected exactly one G29 macro section')
        i = matches[0]
        block = source[sections[i].start():sections[i+1].start() if i+1 < len(sections) else len(source)]
        if block.count(MESH_BEFORE + old + MESH_AFTER) != 1:
            raise ValueError('Expected exact vendor adaptive branch and save sequence in G29')
        if len(re.findall(r'^' + re.escape(old.rstrip('\n')) + r'$', source, re.M)) != 1:
            raise ValueError('Expected exactly one complete unpatched mesh command')
    elif kind == 'save-config':
        old, new = SAVE_OLD, SAVE_NEW
        tree = ast.parse(source)
        classes = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'PrinterConfig']
        if len(classes) != 1:
            raise ValueError('Expected exactly one PrinterConfig class')
        methods = [n for n in classes[0].body if isinstance(n, ast.FunctionDef) and n.name == 'cmd_SAVE_CONFIG_QD']
        if len(methods) != 1:
            raise ValueError('Expected exactly one vendor SAVE_CONFIG_QD method')
        method = methods[0]
        block = '\n'.join(source.split('\n')[method.lineno-1:method.end_lineno])
        if block.count(SAVE_BEFORE + old) != 1 or not block.endswith(old):
            raise ValueError('Expected vendor rename/sync/error block at end of SAVE_CONFIG_QD')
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
    parser.add_argument('kind', choices=['adaptive-mesh', 'save-config', 'reduced-startup-purge'])
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path, help='Create a new file, never overwrite')
    args = parser.parse_args()
    try:
        raw = args.source.read_bytes()
        result = transform(args.kind, raw)
        print(''.join(difflib.unified_diff(raw.decode().splitlines(True), result.decode().splitlines(True), fromfile='original', tofile='patched')), end='')
        print(f'Original SHA-256: {hashlib.sha256(raw).hexdigest()}')
        print(f'Patched  SHA-256: {hashlib.sha256(result).hexdigest()}')
        if args.output:
            with args.output.open('xb') as f:
                f.write(result)
            print(f'Created {args.output}')
    except (OSError, ValueError, SyntaxError) as exc:
        parser.exit(1, f'Refused: {exc}\n')


if __name__ == '__main__':
    main()
