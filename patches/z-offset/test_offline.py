# SPDX-License-Identifier: GPL-3.0-only
# Offline F15 tests; no printer access.
from pathlib import Path
import hashlib
import subprocess
import sys
import tempfile
from unittest.mock import Mock
import unittest,ast,collections,re
from jinja2 import Environment,StrictUndefined
root=None
HASHES = {
    'gcode_move.py': (
        '7bd6f9e88f641f2157bc381c8ad5fb7985ae0c4314c9fd6eccaaa29e1e6a57d5',
        'd85694a11692e7897c0816e11f17e1b6607be0eb9e037a6567b60feb166cd0fb'),
    'gcode_macro.cfg': (
        '26e1971889b196095137bf2a30a7c4887c26c877cc32aa5e6465186805253314',
        'c3a70d58daab8a4eccf7bdd329a7b090d87c3dc16e344da7b0d78e25da12875c'),
}
PATCH_HASH = '7f54433f3865f1971bf05f2a2759f359bd6311737accd2d83883ec16fe6b4cbf'

def verify(raw, expected):
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('Unexpected SHA-256; unsupported file')

def prepare(source, destination):
    patch = Path(__file__).with_name('F15.patch').read_bytes()
    verify(patch, PATCH_HASH)
    original, patched, reverse = [destination / name
                                   for name in ('original', 'patched', 'reverse')]
    for directory in (original, patched, reverse):
        directory.mkdir()
    for name, (old, new) in HASHES.items():
        raw = (source / name).read_bytes()
        verify(raw, old)
        (original / name).write_bytes(raw)
        (patched / name).write_bytes(raw)
    command = ['patch', '--binary', '--batch', '--fuzz=0', '-p1']
    subprocess.run(command + ['--forward'], input=patch, cwd=patched, check=True)
    for name, (old, new) in HASHES.items():
        raw = (patched / name).read_bytes()
        verify(raw, new)
        (reverse / name).write_bytes(raw)
    subprocess.run(command + ['--reverse'], input=patch, cwd=reverse, check=True)
    for name, (old, new) in HASHES.items():
        verify((reverse / name).read_bytes(), old)

env=Environment(variable_start_string='{',variable_end_string='}',undefined=StrictUndefined)
class Cmd(dict):
    def get_float(self,k,d=None,**kw): return float(self[k]) if k in self else d
    def get_int(self,k,d=0): return int(self.get(k,d))
def macro(folder,name):
    s=(root/folder/'gcode_macro.cfg').read_text(encoding='utf8')
    return re.search(r'(?ims)^\[gcode_macro '+name+r'\].*?^gcode[ \t]*[:=](.*?)(?=^\[|\Z)',s)[1]
class Test(unittest.TestCase):
    def init(self,folder):
        self.folder=folder
        code=(root/folder/'gcode_move.py').read_bytes()
        ast.parse(code,feature_version=(3,9))
        d={}
        exec(compile(code,'gcode_move.py','exec'),d)
        cfg=Mock()
        cfg.get_printer().lookup_object().Coord=collections.namedtuple('Coord','x y z e')
        self.obj=d['GCodeMove'](cfg)
        self.obj.move_with_transform=Mock()
    def setUp(self): self.init('patched')
    def render(self,name):
        return env.from_string(macro(self.folder,name)).render(printer={
          'gcode_move':self.obj.get_status(),'save_variables':{'variables':{'z_offset':.12}}}).strip()
    def set(self,**kwargs): self.obj.cmd_SET_GCODE_OFFSET(Cmd(kwargs))
    def reset(self,name):
        line=next(l.strip() for l in macro(self.folder,name).splitlines()
                  if l.strip().startswith('SET_GCODE_OFFSET Z=0'))
        self.set(**dict(x.split('=') for x in line.split()[1:]))
    def save(self): return self.render('save_zoffset')
    def test_old_early_cancel(self):
        self.init('original')
        self.reset('PRINT_START')
        self.assertIn('VALUE=0.0',self.save())
    def test_early_cancel(self):
        self.set(Z=.12)
        self.reset('PRINT_START')
        self.assertFalse(self.save())
        self.obj.move_with_transform.assert_not_called()
    def test_initial(self): self.assertFalse(self.save())
    def test_cancel_cleanup(self):
        self.reset('CANCEL_PRINT')
        self.assertFalse(self.save())
    def test_restore_normal(self):
        self.reset('PRINT_START')
        line=self.render('set_zoffset')
        self.set(**dict(x.split('=') for x in line.split()[1:]))
        self.assertIn('VALUE=0.12',self.save())
    def test_explicit_zero(self):
        self.set(Z=0)
        self.assertIn('VALUE=0.0',self.save())
    def test_adjust(self):
        self.set(Z=.12)
        self.set(Z_ADJUST=-.02)
        self.assertAlmostEqual(float(self.save().split('VALUE=')[1]),.1)
    def test_xy(self):
        self.reset('PRINT_START')
        self.set(X=1)
        self.assertFalse(self.save())
    def test_limit(self):
        self.set(Z=.5)
        self.assertFalse(self.save())
    def test_pause_resume(self):
        self.set(Z=.12)
        a,b=Cmd(NAME='PAUSE'),Cmd(NAME='PAUSEPARK')
        self.obj.cmd_SAVE_GCODE_STATE(a)
        self.reset('PRINT_START')
        self.obj.cmd_SAVE_GCODE_STATE(b)
        self.set(Z=.1)
        self.obj.cmd_RESTORE_GCODE_STATE(b)
        self.assertFalse(self.save())
        self.obj.cmd_RESTORE_GCODE_STATE(a)
        self.assertIn('VALUE=0.12',self.save())
    def test_unchanged_macros(self):
        for name in ['M4029','M4030','M4032','M290','PRINT_END','PAUSE','RESUME_PRINT','G29','M204']:
            self.assertEqual(macro('original',name),macro('patched',name))
    def test_calibration(self):
        for name in ['M4029','M4032']:
            self.assertIn('SAVE_VARIABLE VARIABLE=z_offset VALUE=0',macro('patched',name))
        self.assertNotIn('SAVE_VARIABLE VARIABLE=z_offset',macro('patched','M4030'))
    def test_order(self):
        start=macro('patched','PRINT_START')
        self.assertLess(start.index('Q2_TEMPORARY=1'),start.index('set_zoffset'))
        cancel=macro('patched','CANCEL_PRINT')
        self.assertLess(cancel.index('save_zoffset'),cancel.index('Q2_TEMPORARY=1'))
    def test_only_three_lines(self):
        a,b=[(root/k/'gcode_macro.cfg').read_bytes().splitlines(True) for k in ['original','patched']]
        self.assertEqual(len(a),len(b))
        self.assertEqual([i for i,(x,y) in enumerate(zip(a,b),1) if x!=y],[63,274,528])
if __name__=='__main__':
    if len(sys.argv) != 2:
        sys.exit('Usage: python3 -I -B test_offline.py /path/to/stock/files')
    source = Path(sys.argv.pop(1))
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        prepare(source, root)
        unittest.main(verbosity=2)
