# SPDX-License-Identifier: GPL-3.0-only
# Offline F13 tests. Never connects to a printer.
import ast
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

ORIGINAL = '4a670665d3c98cba44fb5ce57bad6abafbc4eb3a2cf02203630535da5dbc2da5'
PATCHED = 'd4fc965febc015f59f48eaa310a4d60077868753bd2743f5de7cd333785ab6c7'
PATCH = '83edf5c84c5345b4e3ceca2e9c0fd70eba53df20b2f068a01df8ff57dea28dd8'

def verify(raw, expected):
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('Unexpected SHA-256; unsupported file')

def load(raw):
    compile(raw, 'probe.py', 'exec')
    tree = ast.parse(raw, feature_version=(3, 9))
    tree.body = [
        x for x in ast.walk(tree) if isinstance(x, ast.FunctionDef)
        and x.name in ('run_probe', 'calc_probe_z_average')
    ]
    namespace = {}
    exec(compile(tree, 'probe.py', 'exec'), namespace)
    return namespace['run_probe']

def prepare(path):
    raw = path.read_bytes()
    verify(raw, ORIGINAL)
    patch = Path(__file__).with_name('F13.patch').read_bytes()
    verify(patch, PATCH)
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / 'probe.py'
        target.write_bytes(raw)
        command = ['patch', '--binary', '--batch', '--fuzz=0', '-p1']
        subprocess.run(command + ['--forward'], input=patch, cwd=tmp, check=True)
        changed = target.read_bytes()
        verify(changed, PATCHED)
        subprocess.run(command + ['--reverse'], input=patch, cwd=tmp, check=True)
        verify(target.read_bytes(), ORIGINAL)
    return load(raw), load(changed)

old = new = None

class Test(unittest.TestCase):
    def run_case(self, seq, fn=None, n=10, count=2, method='average', fail=False):
        if fn is None:
            fn = new
        self.events = []
        record = self.events.append
        vals = iter(seq)

        def probe(speed):
            record('probe')
            return [1, 2, next(vals)]

        def move(target, speed):
            record(('lift', target[2], speed))
            if fail and 'retry' in self.events:
                raise OSError('Simulated retry retract failure')

        th = NS(get_position=lambda: [1, 2, 0], manual_move=move,
                wait_moves=lambda: record('wait'), dwell=lambda t: record(t))
        cfg = dict(samples=count, samples_tolerance=.02, samples_tolerance_retries=n,
                   sample_retract_dist=3, lift_speed=5, probe_speed=2, samples_result=method)
        self.obj = NS(multi_probe_pending=True, get_probe_params=lambda cmd: cfg,
                      printer=NS(lookup_object=lambda key: th), _probe=probe, results=[],
                      mcu_probe=NS(home_zero=lambda: record('zero')))
        fn(self.obj, NS(error=ValueError, respond_info=lambda msg: record('retry')))
        return self.obj.results[0][2]

    def test_stock_exceeds_limit(self):
        # Exhaust the finite mock sequence, not a physical probing loop.
        self.assertRaises(StopIteration, self.run_case, [0, .04] * 12, old)
        self.assertEqual(self.events.count('retry'), 12)

    def test_limit(self):
        self.assertRaisesRegex(ValueError, 'samples_tolerance', self.run_case, [0, .04] * 11)
        self.assertEqual(self.events.count('zero'), 10)
        self.assertEqual(self.events.count('probe'), 22)
        self.assertEqual(self.obj.results, [])

    def test_zero_budget(self):
        self.assertRaises(ValueError, self.run_case, [0, .04], n=0)
        self.assertNotIn('zero', self.events)

    def test_last_attempt(self):
        self.assertEqual(self.run_case([0, .04] * 10 + [0, .01]), .005)

    def test_recovery_order(self):
        self.assertEqual(self.run_case([0, .04, 0, .01]), .005)
        self.assertEqual(self.events, ['probe', ('lift', 3, 5), 'probe', 'retry',
                                      ('lift', 3.04, 5), 'wait', .05, 'zero', .05,
                                      'probe', ('lift', 3, 5), 'probe'])

    def test_threshold(self):
        self.assertEqual(self.run_case([0, .02]), .01)
        self.assertNotIn('zero', self.events)

    def test_single(self):
        self.assertEqual(self.run_case([.12], count=1), .12)
        self.assertEqual(self.events, ['probe'])

    def test_median(self):
        self.assertEqual(self.run_case([.01, 0, .015], count=3, method='median'), .01)

    def test_retract_failure(self):
        self.assertRaises(OSError, self.run_case, [0, .04], fail=True)
        self.assertIn('retry', self.events)
        self.assertEqual(self.events[-1], ('lift', 3.04, 5))
        self.assertNotIn('zero', self.events)
        self.assertEqual(self.obj.results, [])

    def test_normal_unchanged(self):
        z = self.run_case([.05, .06], old)
        events = self.events
        self.assertEqual(z, self.run_case([.05, .06]))
        self.assertEqual(events, self.events)

if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Usage: python3 -I -B test_offline.py /path/to/stock/probe.py')
    old, new = prepare(Path(sys.argv.pop(1)))
    unittest.main(verbosity=2)
