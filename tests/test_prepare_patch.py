import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from tools.prepare_patch import transform, MESH_OLD, MESH_NEW, SAVE_OLD, SAVE_NEW, MESH_BEFORE, MESH_AFTER, SAVE_BEFORE

MESH = '[gcode_macro G29]\ngcode:\n' + MESH_BEFORE + MESH_OLD + MESH_AFTER + '    {% endif %}\n'
SAVE = 'class PrinterConfig:\n    def cmd_SAVE_CONFIG_QD(self, gcmd):\n        try:\n' + SAVE_BEFORE + SAVE_OLD + '\n'


class PatchTests(unittest.TestCase):
    def test_mesh(self):
        self.assertEqual(transform('adaptive-mesh', MESH.encode()), MESH.replace(MESH_OLD, MESH_NEW).encode())

    def test_save(self):
        self.assertEqual(transform('save-config', SAVE.encode()), SAVE.replace(SAVE_OLD, SAVE_NEW).encode())

    def test_crlf(self):
        raw = SAVE.replace('\n', '\r\n').encode()
        expected = SAVE.replace(SAVE_OLD, SAVE_NEW).replace('\n', '\r\n').encode()
        self.assertEqual(transform('save-config', raw), expected)

    def test_wrong_macro(self):
        with self.assertRaises(ValueError):
            transform('adaptive-mesh', MESH.replace('G29', 'G30').encode())

    def test_reapply_refused(self):
        with self.assertRaises(ValueError):
            transform('save-config', transform('save-config', SAVE.encode()))

    def test_multiple_anchors_refused(self):
        with self.assertRaises(ValueError):
            transform('adaptive-mesh', (MESH + MESH_OLD).encode())

    def test_mixed_endings_refused(self):
        with self.assertRaises(ValueError):
            transform('adaptive-mesh', MESH.replace('\n', '\r\n', 1).encode())

    def test_wrong_mesh_context(self):
        with self.assertRaises(ValueError):
            transform('adaptive-mesh', MESH.replace('G4 P5000', 'G4 P1000').encode())

    def test_wrong_save_class(self):
        with self.assertRaises(ValueError):
            transform('save-config', SAVE.replace('PrinterConfig', 'Unrelated').encode())

    def test_later_save_method_rejected(self):
        raw = SAVE.replace('cmd_SAVE_CONFIG_QD', 'other') + '    def cmd_SAVE_CONFIG_QD(self, gcmd):\n        pass\n'
        with self.assertRaises(ValueError):
            transform('save-config', raw.encode())

    def test_save_tail_changed(self):
        with self.assertRaises(ValueError):
            transform('save-config', (SAVE + '        return 1\n').encode())

    def run_save_fixture(self, pending, sync_status):
        os = Mock()
        os.system.return_value = sync_status
        gcode = SimpleNamespace(error=RuntimeError)
        scope = {'os': os, 'gcode': gcode, 'logging': Mock(),
                 'cfgname': 'config', 'backup_name': 'backup', 'temp_name': 'temp'}
        exec(compile(transform('save-config', SAVE.encode()), 'synthetic fixture', 'exec'), scope)
        obj = scope['PrinterConfig']()
        obj.status_save_pending = pending
        obj.save_config_pending = bool(pending)
        return obj, os

    def test_save_clears_only_mesh(self):
        obj, os = self.run_save_fixture({'bed_mesh kamp': {'points': '1'}, 'input_shaper': {'x': '2'}}, 0)
        obj.cmd_SAVE_CONFIG_QD(None)
        self.assertEqual(obj.status_save_pending, {'input_shaper': {'x': '2'}})
        self.assertTrue(obj.save_config_pending)
        os.system.assert_called_once_with('sync')

    def test_save_clears_last_pending(self):
        obj, _ = self.run_save_fixture({'bed_mesh kamp': {'points': '1'}}, 0)
        obj.cmd_SAVE_CONFIG_QD(None)
        self.assertEqual(obj.status_save_pending, {})
        self.assertFalse(obj.save_config_pending)

    def test_sync_failure_keeps_pending(self):
        obj, _ = self.run_save_fixture({'bed_mesh kamp': {'points': '1'}}, 1)
        with self.assertRaises(RuntimeError):
            obj.cmd_SAVE_CONFIG_QD(None)
        self.assertTrue(obj.save_config_pending)
        self.assertIn('bed_mesh kamp', obj.status_save_pending)


if __name__ == '__main__':
    unittest.main()
