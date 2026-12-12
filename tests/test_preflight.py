import copy
import unittest
from tools.check_firmware import validate_manifest, PACKAGE
from tools.check_idle import validate_status, heater_names

NAMES = ['extruder', 'heater_bed', 'heater_generic chamber']
STATUS = {'heaters': {'available_heaters': NAMES}, 'webhooks': {'state': 'ready'},
          'print_stats': {'state': 'standby'}, 'idle_timeout': {'state': 'Idle'},
          'virtual_sdcard': {'is_active': False},
          **{n: {'temperature': 25.0, 'target': 0.0} for n in NAMES}}
MANIFEST = {'SOC': {'version': '01.01.03.04', 'file': PACKAGE, 'region': 'NA'}}


class PreflightTests(unittest.TestCase):
    def test_valid(self):
        validate_status(STATUS, NAMES)
        validate_manifest(MANIFEST)

    def test_firmware_mismatch(self):
        for field in ('version', 'file', 'region'):
            with self.subTest(field=field):
                data = copy.deepcopy(MANIFEST)
                data['SOC'][field] = 'unexpected'
                with self.assertRaises(ValueError):
                    validate_manifest(data)

    def test_missing_manifest(self):
        with self.assertRaises(KeyError):
            validate_manifest({})

    def test_active_print(self):
        for obj, field, value in [('print_stats', 'state', 'paused'),
                                  ('idle_timeout', 'state', 'Printing'),
                                  ('virtual_sdcard', 'is_active', True),
                                  ('webhooks', 'state', 'shutdown')]:
            with self.subTest(obj=obj):
                data = copy.deepcopy(STATUS)
                data[obj][field] = value
                with self.assertRaises(ValueError):
                    validate_status(data, NAMES)

    def test_invalid_heater(self):
        for field, value in [('temperature', 46), ('temperature', float('nan')),
                             ('temperature', False), ('target', 1)]:
            with self.subTest(field=field, value=value):
                data = copy.deepcopy(STATUS)
                data['heater_generic chamber'][field] = value
                with self.assertRaises(ValueError):
                    validate_status(data, NAMES)

    def test_missing_heater(self):
        data = copy.deepcopy(STATUS)
        del data['heater_bed']
        with self.assertRaises(KeyError):
            validate_status(data, NAMES)

    def test_missing_required_heater_name(self):
        with self.assertRaises(ValueError):
            heater_names({'heaters': {'available_heaters': ['extruder', 'heater_bed']}})

    def test_changed_heater_list(self):
        data = copy.deepcopy(STATUS)
        data['heaters']['available_heaters'] = NAMES[:-1]
        with self.assertRaises(ValueError):
            validate_status(data, NAMES)
