#!/usr/bin/env python3
"""Offline regression using a private matching firmware archive (F13 probe baseline).
Never extracts arbitrary archive paths or connects to a printer. The root guard is
mocked only for temporary offline source trees owned by the test user.
"""
import os,sys,runpy,tarfile,pathlib,tempfile,contextlib,io,hashlib,py_compile
from unittest.mock import patch
if len(sys.argv) != 2 or os.geteuid() == 0:
 raise SystemExit("Run offline as a non-root user: test_offline.py /path/to/private-source.tar.gz")
archive=pathlib.Path(sys.argv[1]).resolve()
here=pathlib.Path(__file__).resolve().parent
m=runpy.run_path(str(here/'qidi-q2-localization-0.2.1.py'))
core=runpy.run_path(str(here/'qidi-q2-localization-0.1.2.py'))
sha=lambda b:hashlib.sha256(b).hexdigest()
for variant in ('OEM','F15'):
 with tempfile.TemporaryDirectory() as d,tarfile.open(archive) as t:
  root=pathlib.Path(d)/'root'; backup=pathlib.Path(d)/'ext'; core_backup=pathlib.Path(d)/'core'; initial={}
  for rel in set(m['MANIFEST'])|set(core['MANIFEST']):
   a=t.extractfile(rel).read()
   if rel==core['MACRO'] and variant=='F15':
    ls=a.splitlines(keepends=True)
    ls[62]=ls[62].replace(b'printer.gcode_move.homing_origin.z < 0.5',b'printer.gcode_move.q2_z_offset_valid and printer.gcode_move.homing_origin.z < 0.5')
    for i in (274,528): ls[i-1]=ls[i-1].replace(b'Z=0 MOVE=0',b'Z=0 MOVE=0 Q2_TEMPORARY=1')
    a=b''.join(ls);assert sha(a)==core['F15_SPEC']['original']
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(a);p.chmod(t.getmember(rel).mode);initial[rel]=a
  def run(inst,action,bk):
   with patch.object(sys,'argv',['test',action,'--root',str(root),'--backup',str(bk)]),patch.object(os,'geteuid',return_value=0),contextlib.redirect_stdout(io.StringIO()) as out:
    inst['main']()
   return out.getvalue()
  try: run(m,'apply',backup)
  except RuntimeError as e: assert 'Core localization 0.1.2 not detected' in str(e)
  else: raise AssertionError('missing core accepted')
  assert not backup.exists()
  run(core,'apply',core_backup)
  baseline={rel:(root/rel).read_bytes() for rel in initial}
  expected=dict(baseline)
  for rel,spec in m['MANIFEST'].items():
   assert sha(baseline[rel])==spec['original']
   b=baseline[rel]
   for x,y,n in spec['rules']: assert b.count(x.encode())==n;b=b.replace(x.encode(),y.encode())
   assert sha(b)==spec['patched'];expected[rel]=b
  rel='klipper/klippy/extras/ai_func_manager.py';source=root/rel
  pyc=pathlib.Path(py_compile.compile(str(source),doraise=True));other=pyc.parent/'other.cpython-312.pyc';other.write_bytes(b'other')
  def state(data):
   for rel,a in data.items():
    p=root/rel;assert p.read_bytes()==a,rel;assert p.stat().st_mode&0o777==t.getmember(rel).mode&0o777
  assert variant in run(m,'check',backup);run(m,'dry-run',backup);state(baseline);assert pyc.exists() and not backup.exists()
  run(m,'apply',backup);state(expected);assert not pyc.exists() and other.exists()
  for rel in m['MANIFEST']: assert (backup/rel).read_bytes()==baseline[rel]
  run(m,'apply',backup);state(expected)
  run(m,'rollback',backup);state(baseline);run(m,'rollback',backup);state(baseline)
  assert 'patched' in run(core,'check',core_backup)
  # Verify mismatch is refused before modifying any other source.
  last=root/list(m['MANIFEST'])[-1];a=last.read_bytes();last.write_bytes(a+b'\n')
  try: run(m,'apply',backup)
  except RuntimeError as e: assert 'Hash mismatch' in str(e)
  else: raise AssertionError('hash mismatch accepted')
  last.write_bytes(a);state(baseline)
  corrupt=backup/list(m['MANIFEST'])[-1];a=corrupt.read_bytes();corrupt.write_bytes(b'bad')
  try: run(m,'apply',backup)
  except RuntimeError as e: assert 'Invalid backup' in str(e)
  else: raise AssertionError('backup corruption accepted')
  corrupt.write_bytes(a);state(baseline)
  globals_=m['main'].__globals__;write=globals_['atomic_write'];calls=[]
  def fail(p,b,ref,fresh_mtime):
   if fresh_mtime:
    calls.append(p)
    if len(calls)==2: raise OSError('simulated error')
   return write(p,b,ref,fresh_mtime)
  with patch.dict(globals_,{'atomic_write':fail}):
   try: run(m,'apply',backup)
   except OSError: pass
   else: raise AssertionError('injected failure not raised')
  state(baseline)
  # F18 over L01: L02 check/rollback keep F18 byte-exact; L02 apply/dry-run and L01 rollback refuse.
  run(m,'apply',backup);state(expected)
  mac=root/core['MACRO'];l01m=mac.read_bytes()
  assert l01m.count(m['F18_ORIGINAL'])==1 and l01m.count(m['F18_PATCHED'])==0
  f18m=l01m.replace(m['F18_ORIGINAL'],m['F18_PATCHED']);mac.write_bytes(f18m)
  if variant=='F15': assert sha(f18m)=='9561860cb2833583f2bb945d2fbee57bf9bf1e4baa1cd5df45dc259020c3936c'
  assert '+ F18' in run(m,'check',backup)
  for action in ('apply','dry-run'):
   try: run(m,action,backup)
   except RuntimeError as e: assert 'F18 detected' in str(e)
   else: raise AssertionError('L02 '+action+' over F18 accepted')
  state({**expected,core['MACRO']:f18m})
  try: run(core,'rollback',core_backup)
  except RuntimeError as e: assert 'Unknown macro checksum' in str(e)
  else: raise AssertionError('L01 rollback over F18 accepted')
  run(m,'rollback',backup);state({**baseline,core['MACRO']:f18m})
  run(m,'rollback',backup);state({**baseline,core['MACRO']:f18m})
  print('PASS',variant,'+ F18: L02 check/rollback keep F18; L02 apply/dry-run and L01 rollback refused; F18 macro SHA-256',sha(f18m))
  mac.write_bytes(l01m);state(baseline)
  run(core,'rollback',core_backup);state(initial)
  print('PASS',variant,'prerequisite, read-only, apply, hashes, backups, exact cache removal, repeat apply and rollback, corrupt backup / hash mismatch, failed write recovery, full two-stage rollback')
