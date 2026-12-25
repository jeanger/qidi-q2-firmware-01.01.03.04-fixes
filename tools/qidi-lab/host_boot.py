#!/usr/bin/env python3
"""Offline-only QIDI/Klipper file-output baseline; no printer connection.

Run only through the documented local QEMU/bubblewrap sandbox. The stronger
self-test and this public boot helper are separate from the private F12 tests.
"""
import argparse
import faulthandler
import importlib
import os
from pathlib import Path
import shutil
import sys
import types


def require(condition, message):
    if not condition:
        raise SystemExit('LAB REFUSED: ' + message)


def selftest():
    require(os.geteuid() == 65534, 'expected sandbox UID 65534')
    for ns in ('net', 'pid'):
        host = os.environ.get('LAB_HOST_' + ns.upper() + 'NS')
        require(host and os.readlink('/proc/self/ns/' + ns) != host,
                'expected separate ' + ns + ' namespace')
    status = dict(line.split(':', 1) for line in Path('/proc/self/status').read_text().splitlines() if ':' in line)
    require(int(status['CapEff'].strip(), 16) == 0, 'effective capabilities present')
    require(int(status['CapPrm'].strip(), 16) == 0, 'permitted capabilities present')
    require(status.get('NoNewPrivs', '').strip() == '1', 'NoNewPrivs not set')
    mounts = {}
    for line in Path('/proc/self/mountinfo').read_text().splitlines():
        left, right = line.split(' - ', 1)
        fields = left.split()
        mounts[fields[4]] = (fields[5].split(','), right.split()[0])
    for path in ('/', '/mods', '/tests'):
        require(path in mounts and 'ro' in mounts[path][0], 'expected read-only ' + path)
    for path in ('/home', '/out', '/tmp'):
        require(path in mounts and mounts[path][1] == 'tmpfs', 'expected tmpfs ' + path)
    for path in ('/dev/serial', '/dev/ttyUSB0', '/mnt/c', '/run/dbus/system_bus_socket'):
        require(not Path(path).exists(), 'unexpected host resource ' + path)
    interfaces = [line.split(':', 1)[0].strip() for line in Path('/proc/net/dev').read_text().splitlines()[2:] if ':' in line]
    require(set(interfaces) <= {'lo'}, 'unexpected network interface')
    probe = Path('/out/.selftest')
    with probe.open('x') as out:
        out.write('synthetic\n')
    probe.unlink()
    print('LAB_SELFTEST_OK', flush=True)


def disable_sandbox_services(cfg):
    # Only the tmpfs copy is edited; the original config remains read-only.
    skip = False
    disabled = set()
    result = []
    for line in cfg.read_text(encoding='utf-8').splitlines(keepends=True):
        head = line.lstrip()
        if head.startswith('[') and ']' in head:
            section = head[1:head.index(']')].strip()
            skip = section in {'d_bus_service_manager', 'ai_func_manager'}
            if skip:
                disabled.add(section)
        if skip and head.strip() and not head.startswith(('#', ';')):
            line = '# OFFLINE ONLY: ' + line
        result.append(line)
    cfg.write_text(''.join(result), encoding='utf-8')
    print('LAB_DISABLED_SERVICES', sorted(disabled), flush=True)


def boot():
    mods = Path('/mods')
    home = Path('/home/qidi')
    data = home / 'printer_data'
    os.environ['HOME'] = str(home)
    for name in ('gcodes', '.cache', 'database', 'logs'):
        (data / name).mkdir(parents=True, exist_ok=True)
    for name in ('mcu.dict', 'THR.dict', 'box.dict', 'filament-0.4.json'):
        require((mods / name).is_file(), 'missing local input: ' + name)
    shutil.copytree(mods / 'cfg', data / 'config')
    cfg = data / 'config/printer.cfg'
    disable_sandbox_services(cfg)
    db = home / 'QIDI_Client/resource/filament_config'
    db.mkdir(parents=True)
    shutil.copyfile(mods / 'filament-0.4.json', db / 'filament-0.4.json')
    os.chdir('/out')
    sys.path.insert(0, str(mods / 'klippy'))

    # Optional UI dependencies used by the earlier offline harness. These are
    # inert placeholders, NOT functional D-Bus or GObject emulation.
    class Unavailable(types.ModuleType):
        def __getattr__(self, name):
            if name.startswith('__'):
                raise AttributeError(name)
            return Unavailable(name)
        def __call__(self, *args, **kwargs):
            return Unavailable('placeholder')
        def __iter__(self):
            return iter(())
    stubbed = []
    for name in ('dbus', 'dbus.service', 'dbus.mainloop', 'dbus.mainloop.glib', 'gi', 'gi.repository'):
        try:
            importlib.import_module(name)
        except ImportError:
            sys.modules[name] = Unavailable(name)
            stubbed.append(name)
    print('LAB_OPTIONAL_STUBS', stubbed, flush=True)

    import mcu
    import klippy
    original_lookup = mcu.MCU.lookup_command
    def lookup(self, command, cq=None):
        if command == 'get_boot_reason':
            raise RuntimeError('No boot-reason response in file-output mode')
        return original_lookup(self, command, cq)
    mcu.MCU.lookup_command = lookup

    # File-output mode has no MCU replies. Explicitly synthetic defaults allow
    # host initialization; they are NOT readings or evidence of hardware safety.
    class SyntheticReply(dict):
        def __missing__(self, field):
            return b'\x00' * 8 if field in ('response', 'data') else 0
        def get(self, field, default=None):
            return self[field]
    queries = set()
    def reply(self, *args, **kwargs):
        name = self._response
        if name not in queries:
            print('LAB_SYNTHETIC_QUERY', name, flush=True)
            queries.add(name)
        return SyntheticReply()
    mcu.CommandQueryWrapper._do_send = reply

    ready = False
    original_connect = klippy.Printer._connect
    def connect(self, eventtime):
        nonlocal ready
        original_connect(self, eventtime)
        if self.get_state_message()[1] == 'ready' and not self.is_shutdown():
            ready = True
            print('LAB_READY', flush=True)
    klippy.Printer._connect = connect
    Path('/out/in.gcode').write_text('M115\n', encoding='ascii')
    sys.argv = ['klippy.py', str(cfg), '-i', '/out/in.gcode', '-o', '/out/o.serial', '-v',
                '-d', '/mods/mcu.dict', '-d', 'THR=/mods/THR.dict', '-d', 'mcu_box1=/mods/box.dict']
    faulthandler.dump_traceback_later(150, exit=True)
    try:
        klippy.main()
    finally:
        faulthandler.cancel_dump_traceback_later()
    require(ready, 'Klipper did not reach ready')
    print('LAB_BASELINE_OK (synthetic MCU replies; no hardware validation)', flush=True)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('mode', choices=('selftest', 'boot'))
    mode = args.parse_args().mode
    selftest()
    if mode == 'boot':
        boot()


if __name__ == '__main__':
    main()
