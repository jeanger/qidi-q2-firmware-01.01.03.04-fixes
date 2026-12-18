# SPDX-License-Identifier: GPL-3.0-only
import configparser
import subprocess
import os,sys,types,tempfile,logging,unittest,hashlib,ast
from pathlib import Path
from unittest.mock import patch,Mock
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parent
def load(folder,digest):
    raw=folder.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest: raise ValueError(folder)
    ast.parse(raw,feature_version=(3,9))
    d={}
    with patch.dict(sys.modules,requests=types.ModuleType('requests')):
        exec(compile(raw,folder,'exec'),d)
    return d['SaveVariables']
def prepare(source):
    global old, new
    digest = '4b7f1c7a0548d33ab59083a678a68bcfe7464ffbcb3ecb5eb93592d430f88160'
    with tempfile.TemporaryDirectory() as work:
        candidate = Path(work) / 'save_variables.py'
        candidate.write_bytes(source.read_bytes())
        old = load(candidate, digest)
        command = ['patch', '--binary', '--batch', '--fuzz=0', '-p1']
        data = (root / 'F12.patch').read_bytes()
        subprocess.run(command + ['--forward'], input=data, cwd=work, check=True)
        new = load(candidate, '5e3230ddfa4ea90fa8d46de80f96891a5179e0ca2ff63baa2cb4e6ccb6896ed8')
        subprocess.run(command + ['--reverse'], input=data, cwd=work, check=True)
        if hashlib.sha256(candidate.read_bytes()).hexdigest() != digest:
            raise ValueError('Reverse patch failed verification')

class Cmd(dict):
    error=ValueError
class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p=Path(tmp.name)/'vars.cfg'
        self.data=b'[Variables]\na = 1\n\n'
        self.p.write_bytes(self.data)
        self.cfg=Mock()
        self.cfg.get.return_value=str(self.p)
        self.cfg.get_printer.return_value.command_error=ValueError
        self.s=new(self.cfg)
    def save(self,k='b',v='2'):
        self.s.cmd_SAVE_VARIABLE(Cmd(VARIABLE=k,VALUE=v))
    def paths(self):
        return [self.save,lambda:self.s.save_variable('Variables','c','3'),
                lambda:self.s._save_ai_error_code('Grüße')]
    def test_roundtrip(self):
        for f in self.paths(): f()
        self.assertEqual(new(self.cfg).allVariables,dict(a=1,b=2,c=3,qdc_ai_error_code='Grüße'))
    def test_no_write(self):
        with patch('tempfile.NamedTemporaryFile',side_effect=AssertionError):
            self.save('a','1')
    def test_mixed_threads(self):
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(lambda i:self.save('k%d'%i,str(i)) if i%2 else
                          self.s.save_variable('Variables','k%d'%i,str(i)),range(40)))
        self.assertEqual(new(self.cfg).allVariables,dict(a=1,**{'k%d'%i:i for i in range(40)}))
    def test_failure_matrix(self):
        for target in ['configparser.ConfigParser.write','tempfile.NamedTemporaryFile',
                       'os.fchmod','os.fsync','os.replace']:
            for i,fn in enumerate(self.paths()):
                with self.subTest(target=target,path=i),patch(target,side_effect=OSError(28,'injected')) as m:
                    if i==2: fn()
                    else: self.assertRaises(ValueError,fn)
                    self.assertTrue(m.called)
                    self.assertEqual(self.p.read_bytes(),self.data)
                    self.assertEqual(self.s.allVariables,{'a':1})
                    self.assertEqual(list(self.p.parent.iterdir()),[self.p])
    def test_directory_error(self):
        with patch('os.fsync',side_effect=[None,OSError(5,'directory')]):
            self.assertRaises(ValueError,self.save)
        self.assertTrue(self.s._dir_pending)
        self.assertEqual(self.s.allVariables,dict(a=1,b=2))
        self.save()
        self.assertFalse(self.s._dir_pending)
    def test_metadata(self):
        self.p.chmod(0o640)
        a=self.p.stat()
        self.save()
        b=self.p.stat()
        self.assertEqual((a.st_mode,a.st_uid,a.st_gid),(b.st_mode,b.st_uid,b.st_gid))
        self.assertNotEqual(a.st_ino,b.st_ino)
    def test_link(self):
        os.link(self.p,self.p.parent/'other')
        self.assertRaises(ValueError,self.save)
    def test_symlink(self):
        q=self.p.rename(self.p.parent/'other')
        self.p.symlink_to(q)
        self.assertRaises(ValueError,self.save)
    def test_external_previous_edit(self):
        self.p.write_bytes(b'[Variables]\nx = 3\n[Extra]\ny = 4\n')
        self.save()
        self.assertEqual(self.s.allVariables,dict(x=3,b=2))
        self.assertEqual(self.s.load_variable('Extra','y'),'4')
    def test_invalid(self):
        self.assertRaises(ValueError,self.s.save_variable,'Variables','a','invalid')
        self.assertEqual(self.p.read_bytes(),self.data)
    def test_stock_loss(self):
        self.s=old(self.cfg)
        with patch('configparser.ConfigParser.write',side_effect=OSError(28,'injected')):
            self.assertRaises(ValueError,self.save)
        self.assertEqual(self.p.read_bytes(),b'')
    def test_first_start(self):
        self.p.unlink()
        self.s=new(self.cfg)
        self.save()
        self.assertEqual(self.s.allVariables,dict(b=2))
if __name__=='__main__':
    if len(sys.argv) != 2:
        sys.exit("Supply the path to a private, original save_variables.py")
    prepare(Path(sys.argv.pop()))
    logging.disable(logging.CRITICAL)
    unittest.main(verbosity=2)
