"""Offline tests for the pinned Q2 sources. No connection to a printer."""
import ast
import configparser
import difflib
import hashlib
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parent
HASH = json.loads((ROOT / "hashes.json").read_text())
BOX = 'heater_generic heater_box1'


def verify(directory, kind):
    result = {}
    for name in ('heaters.py', 'box_config.py'):
        raw = (directory / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != HASH[kind][name]:
            raise ValueError(f"{kind}/{name}: SHA256 mismatch")
        if b'\n' in raw.replace(b'\r\n', b''):
            raise ValueError("Unexpected line endings")
        ast.parse(raw, feature_version=(3, 9))
        result[name] = raw
    return result


class Wrapper:
    """Emulate ConfigWrapper's access dictionary, not all of Klipper."""
    error = configparser.Error

    def __init__(self, printer, fileconfig, tracking, section):
        self.printer, self.fileconfig = printer, fileconfig
        self.access_tracking, self.section = tracking, section

    def get_printer(self):
        return self.printer

    def get_name(self):
        return self.section

    def getsection(self, name):
        return Wrapper(self.printer, self.fileconfig, self.access_tracking, name)

    def get(self, name, *default, cast=str, **kw):
        if self.fileconfig.has_option(self.section, name):
            value = cast(self.fileconfig.get(self.section, name))
            for key, check in [('minval', float.__lt__), ('maxval', float.__gt__),
                               ('above', float.__le__)]:
                if key in kw and check(value, kw[key]):
                    raise self.error(name)
        elif default:
            value = default[0]
        else:
            raise self.error(name)
        if value is not None:
            self.access_tracking[(self.section.lower(), name.lower())] = value
        return value

    def getfloat(self, name, *default, **kw):
        return self.get(name, *default, cast=float, **kw)

    def getboolean(self, name, default):
        return self.get(name, default, cast=lambda x: x.lower() == 'true')

    def getchoice(self, name, choices):
        return choices[self.get(name)]


def load(raw):
    # All imports from the printer are replaced with stand-ins.
    deps = {'configfile': types.SimpleNamespace(ConfigWrapper=Wrapper),
            'mockextras': types.ModuleType('mockextras')}
    for name in ('box_stepper', 'verify_heater', 'temperature_sensor',
                 'box_heater_fan', 'controller_fan', 'box_rfid'):
        setattr(deps['mockextras'], name, Mock())
    h = types.ModuleType('mockextras.heaters')
    b = types.ModuleType('mockextras.box_config')
    b.__package__ = 'mockextras'
    with patch.dict(sys.modules, deps):
        exec(compile(raw['heaters.py'], 'heaters.py', 'exec'), h.__dict__)
        exec(compile(raw['box_config.py'], 'box_config.py', 'exec'), b.__dict__)
    return h, b


def fixture(modules, section=BOX, **overrides):
    h, _ = modules
    parent = Mock()
    parent.get_start_args.return_value = {}
    parent.command_error = ValueError
    registry = h.PrinterHeaters(parent)
    pin = Mock()
    devices = {'heaters': registry, 'pins': pin, 'toolhead': Mock(), 'gcode': Mock()}
    parent.lookup_object.side_effect = devices.__getitem__
    fc = configparser.ConfigParser()
    values = dict(min_temp=-100, max_temp=100, target_max_temp=90,
                  control='pid', heater_pin='dummy', pid_Kp=1, pid_Ki=1, pid_Kd=1,
                  sensor_type='mock', i2c_address=1, i2c_bus='fake', i2c_mcu='fake')
    values.update(overrides)
    fc[section] = {k: str(v) for k, v in values.items() if v is not None}
    cfg = Wrapper(parent, fc, {}, section)
    return cfg, registry


def heater(modules, section=BOX, **kw):
    cfg, registry = fixture(modules, section, **kw)
    sensor = Mock()
    sensor.get_report_time_delta.return_value = 0.3
    obj = modules[0].Heater(cfg, sensor)
    registry.heaters[obj.short_name] = obj
    return obj


def command(obj, t):
    gcmd = Mock()
    gcmd.get_float.return_value = t
    gcmd.get_int.return_value = 0
    obj.cmd_SET_HEATER_TEMPERATURE(gcmd)


class Checks(unittest.TestCase):
    def test_hash_refuses_modified_file(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            for name, data in original.items():
                (d / name).write_bytes(data + b' ')
            with self.assertRaises(ValueError):
                verify(d, 'original')

    def test_patch_reproduces_diff(self):
        diff = b''
        for name in ('heaters.py', 'box_config.py'):
            diff += b''.join(difflib.diff_bytes(
                difflib.unified_diff, original[name].splitlines(True),
                modified[name].splitlines(True), ('a/'+name).encode(), ('b/'+name).encode()))
        self.assertEqual(diff, (ROOT/'F10-F11.patch').read_bytes())

    def test_real_box_builder_and_heater(self):
        for mods in (stock, candidate):
            for num in (0, 1, 2, 3):
                label = 'heater_generic heater_box%d' % (num+1)
                cfg, reg = fixture(mods, label)
                parent_name = 'box_config box%d' % num
                values = {k+'_heater_generic':v for k,v in cfg.fileconfig[label].items()}
                values.update(max_error_verify_heater='60', check_gain_time_verify_heater='30',
                              is_box_heater_verify_heater='true')
                cfg.fileconfig[parent_name] = values
                parent = cfg.getsection(parent_name)
                builder = mods[1].Boxconfig.__new__(mods[1].Boxconfig)
                builder.printer, builder.box_num = parent.printer, num
                child = builder.build_config(label, 3, 'heater_generic', parent)
                sensor = Mock()
                sensor.get_report_time_delta.return_value = .3
                reg.have_load_sensors = True
                reg.sensor_factories['mock'] = lambda c: sensor
                obj = reg.setup_heater(child)
                sensor.setup_minmax.assert_called_once_with(-100., 100.)
                self.assertEqual(obj.target_max_temp, 90)
                obj.printer.load_object.assert_any_call(child, 'verify_heater '+obj.short_name)
                observed = {k:v for (s,k),v in parent.access_tracking.items()
                            if s==label and 'temp' in k}
                if mods is stock:
                    self.assertEqual(observed, {})
                else:
                    for k,v in dict(min_temp=-100,max_temp=100,target_max_temp=90,
                                    target_min_temp=0).items():
                        self.assertEqual(observed[k],v)
                    with self.assertRaises(ValueError):
                        command(obj, 91)
                obj.mcu_pwm.set_pwm.assert_not_called()

    def test_isolated_other_wrappers(self):
        cfg,_ = fixture(candidate)
        cfg.get = lambda name: 'dummy'
        builder = candidate[1].Boxconfig.__new__(candidate[1].Boxconfig)
        builder.printer, builder.box_num = cfg.printer, 0
        for kind in ('controller_fan','box_heater_fan','temperature_sensor','box_rfid','stepper'):
            child = builder.build_config(kind+' test', 0, kind, cfg)
            self.assertIsNot(child.access_tracking, cfg.access_tracking)

    def test_stock_gap(self):
        obj = heater(stock)
        for t in (91, 100):
            command(obj,t)
            self.assertEqual(obj.target_temp,t)
        with self.assertRaises(ValueError):
            command(obj,101)
        obj.alter_target(99)
        self.assertEqual(obj.target_temp,99)

    def test_commands(self):
        obj = heater(candidate)
        for t in (0, .1, 45, 65, 89.99, 90, 0):
            command(obj,t)
            self.assertEqual(obj.target_temp,t)
        obj.mcu_pwm.set_pwm.assert_not_called()

    def test_rejected_targets_preserve_previous(self):
        obj = heater(candidate)
        command(obj,45)
        for t in (-1, 90.01, 91, 100, 101, float('nan'),float('inf'),-float('inf')):
            for send in (command, lambda x,y:x.set_temp(y)):
                with self.assertRaises(ValueError):
                    send(obj,t)
                self.assertEqual(obj.target_temp,45)

    def test_internal_target(self):
        obj = heater(candidate)
        for t in (45, 65, 90, 0):
            obj.alter_target(t)
            self.assertEqual(obj.target_temp,t)
        for t in (-1,90.01,101,float('nan'),float('inf'),-float('inf')):
            obj.set_temp(45)
            with self.assertLogs(level='WARNING'):
                obj.alter_target(t)
            self.assertEqual(obj.target_temp,0.)

    def test_stricter_settings_and_off(self):
        for kw in (dict(min_temp=10,max_temp=60),dict(target_min_temp=10,target_max_temp=60)):
            obj = heater(candidate, **kw)
            for t in (10,60,0):
                command(obj,t)
                self.assertEqual(obj.target_temp,t)
            for t in (9,61):
                with self.assertRaises(ValueError):
                    command(obj,t)
            obj.set_temp(45)
            obj.printer.lookup_object('heaters').turn_off_all_heaters()
            self.assertEqual(obj.target_temp,0.)

    def test_invalid_config(self):
        for opts in (dict(target_max_temp=None),dict(target_max_temp=0),
                     dict(target_max_temp='nan'),dict(min_temp='-inf'),
                     dict(target_min_temp=95),dict(max_temp='inf')):
            with self.assertRaises(configparser.Error):
                heater(candidate,**opts)

    def test_other_heaters(self):
        for name in ('extruder','heater_bed','heater_generic chamber',
                     'heater_generic heater_box_fan','heater_generic other'):
            for t in (0,45,91,101):
                results=[]
                for mods in (stock,candidate):
                    obj = heater(mods,name)
                    try:
                        command(obj,t)
                        result=obj.target_temp
                    except ValueError as exc:
                        result=str(exc)
                    obj.alter_target(t)
                    results.append((result,obj.target_temp))
                self.assertEqual(*results)

    def test_unchanged_control(self):
        for name in ('ControlPID','ControlBangBang','PrinterHeaters'):
            def body(src):
                tree=ast.parse(src['heaters.py'])
                return ast.dump(next(n for n in tree.body if getattr(n,'name',None)==name))
            self.assertEqual(body(original),body(modified))
        for name in ('temperature_callback','_handle_shutdown','set_pwm','cmd_SET_HEATER_TEMPERATURE'):
            def method(src):
                tree=ast.parse(src['heaters.py'])
                return ast.dump(next(n for n in ast.walk(tree) if getattr(n,'name',None)==name))
            self.assertEqual(method(original),method(modified))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Usage: python -I -B test_offline.py DIRECTORY_WITH_ORIGINALS')
    original = verify(Path(sys.argv.pop()), 'original')
    with tempfile.TemporaryDirectory() as work:
        directory = Path(work)
        for name, raw in original.items():
            (directory / name).write_bytes(raw)
        patch_cmd = ['patch', '--binary', '--batch', '--fuzz=0', '-p1']
        data = (ROOT / 'F10-F11.patch').read_bytes()
        subprocess.run(patch_cmd + ['--forward'], input=data, cwd=work, check=True)
        modified = verify(directory, 'patched')
        subprocess.run(patch_cmd + ['--reverse'], input=data, cwd=work, check=True)
        verify(directory, 'original')
    stock, candidate = load(original), load(modified)
    unittest.main(verbosity=2)
