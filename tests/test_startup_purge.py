"""F20 synthetic fixtures only; not a copy of the vendor macro file."""
import hashlib
import unittest
from unittest.mock import patch

from jinja2 import Environment, StrictUndefined
from tools import prepare_patch as helper

FIXTURE = (
    '[gcode_macro CLEAR_NOZZLE_PLR]\ngcode:\n    G1 E80 F300\n'
    '[gcode_macro CLEAR_NOZZLE]\ngcode:\n'
    '    G92 E0\n    G1 E5 F80\n    G92 E0\n'
    + helper.PURGE_OLD + '    G92 E0\n    G1 E-2 F200\n'
    '[gcode_macro PRINT_START]\ngcode:\n'
    '    BOX_PRINT_START EXTRUDER=0\n'
    '    EXTRUSION_AND_FLUSH HOTEND={hotendtemp}\n'
    '    SET_PRINT_SUB_STATUS SUB_STATUS=clear_nozzle\n'
    + helper.PURGE_CALL_OLD +
    '[gcode_macro OTHER]\ngcode:\n'
    + helper.PURGE_CALL_OLD + '    CLEAR_NOZZLE HOTEND=260\n'
).encode()


class StartupPurgeTests(unittest.TestCase):
    def generate_fixture(self, raw):
        # Substitute the digest only in this test, never in the CLI.
        with patch.object(helper, 'PURGE_INPUT_SHA256', hashlib.sha256(raw).hexdigest()):
            return helper.transform('reduced-startup-purge', raw)

    def test_exact_input_gate(self):
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            helper.transform('reduced-startup-purge', FIXTURE)

    def test_only_two_lines_change(self):
        result = self.generate_fixture(FIXTURE)
        expected = FIXTURE.replace(
            b'    G92 E0\n    G1 E5 F80\n    G92 E0\n' + helper.PURGE_OLD.encode(),
            b'    G92 E0\n    G1 E5 F80\n    G92 E0\n' + helper.PURGE_NEW.encode()
        ).replace(
            b'    SET_PRINT_SUB_STATUS SUB_STATUS=clear_nozzle\n' + helper.PURGE_CALL_OLD.encode(),
            b'    SET_PRINT_SUB_STATUS SUB_STATUS=clear_nozzle\n' + helper.PURGE_CALL_NEW.encode()
        )
        self.assertEqual(result, expected)
        self.assertEqual(result.count(helper.PURGE_OLD.encode()), 1)
        self.assertEqual(result.count(helper.PURGE_CALL_OLD.encode()), 1)

    def test_crlf_preserved(self):
        self.assertEqual(self.generate_fixture(FIXTURE.replace(b'\n', b'\r\n')),
                         self.generate_fixture(FIXTURE).replace(b'\n', b'\r\n'))

    def test_mixed_endings_preserved(self):
        expected = self.generate_fixture(FIXTURE)
        original_lines = FIXTURE.split(b'\n')
        expected_lines = expected.split(b'\n')
        for mixed_index in range(len(original_lines) - 1):
            with self.subTest(mixed_index=mixed_index):
                def mixed(lines):
                    return b'\n'.join(line + (b'\r' if i == mixed_index else b'')
                                       for i, line in enumerate(lines))
                self.assertEqual(self.generate_fixture(mixed(original_lines)), mixed(expected_lines))

    def test_bare_cr_refused(self):
        with self.assertRaisesRegex(ValueError, 'bare CR'):
            self.generate_fixture(FIXTURE.replace(b'\n', b'\r', 1))

    def test_wrong_context_refused(self):
        for raw in (FIXTURE.replace(b'G1 E5 F80', b'G1 E6 F80'),
                    FIXTURE.replace(b'[gcode_macro PRINT_START]', b'[gcode_macro XYZ]'),
                    FIXTURE.replace(b'G1 E-2 F200', b'G1 E-3 F200'),
                    FIXTURE.replace(b'SUB_STATUS=clear_nozzle', b'SUB_STATUS=other'),
                    FIXTURE + b'[gcode_macro CLEAR_NOZZLE]\ngcode:\n    G28\n',
                    FIXTURE.replace(helper.PURGE_CALL_OLD.encode(),
                                    helper.PURGE_CALL_OLD.encode() * 2, 1)):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    self.generate_fixture(raw)

    def test_reapply_refused_even_with_fixture_digest(self):
        with self.assertRaises(ValueError):
            self.generate_fixture(self.generate_fixture(FIXTURE))

    def test_klipper_style_jinja_render(self):
        env = Environment(variable_start_string='{', variable_end_string='}',
                          undefined=StrictUndefined)
        macro = env.from_string(helper.PURGE_NEW.strip())
        for params, length in (({}, 80), ({'REDUCED_PURGE': '1'}, 40),
                               ({'REDUCED_PURGE': '0'}, 80),
                               ({'REDUCED_PURGE': '2'}, 80),
                               ({'REDUCED_PURGE': '1.5'}, 80),
                               ({'REDUCED_PURGE': 'invalid'}, 80)):
            with self.subTest(params=params):
                self.assertEqual(macro.render(params=params), f'G1 E{length} F300')
        call = env.from_string(helper.PURGE_CALL_NEW.strip())
        self.assertEqual(call.render(hotendtemp=230),
                         'CLEAR_NOZZLE HOTEND=230 REDUCED_PURGE=1')
