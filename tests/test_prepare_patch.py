import unittest
from tools.prepare_patch import transform, MESH_OLD, MESH_NEW, SAVE_OLD, SAVE_NEW

MESH = '[gcode_macro G29]\ngcode:\n    {% if 1 %}\n' + MESH_OLD + '    {% endif %}\n'
SAVE = 'class PrinterConfig:\n    def cmd_SAVE_CONFIG_QD(self, gcmd):\n        try:\n' + SAVE_OLD + '\n'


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


if __name__ == '__main__':
    unittest.main()
