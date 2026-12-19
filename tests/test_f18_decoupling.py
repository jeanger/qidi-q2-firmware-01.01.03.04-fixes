"""Public offline tests for F18 baseline independence and L02 rollback over F18.

Synthetic fixtures are built from the real F15/F18 patch hunks and the real L01/L02
rules. Hash tables are replaced by the fixtures' own hashes, so the real vendor
files are not needed. No printer access.
"""
import contextlib
import hashlib
import io
import os
import runpy
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
PAUSE = runpy.run_path(str(REPO / "patches" / "pause" / "test_offline.py"))
CORE_PATH = REPO / "patches" / "localization" / "qidi-q2-localization-0.1.2.py"
EXT_PATH = REPO / "patches" / "localization" / "qidi-q2-localization-0.2.1.py"
MACRO = "printer_data/config/klipper-macros-qd/gcode_macro.cfg"
F18 = (REPO / "patches" / "pause" / "F18.patch").read_bytes()
F15 = (REPO / "patches" / "z-offset" / "F15.patch").read_bytes()
F15_MACRO = F15[F15.index(b"--- a/gcode_macro.cfg"):]
L01_OLD = "SMART_STATUS 状态更新:".encode()
L01_NEW = b"SMART_STATUS Status updated:"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def hunks(patch_bytes):
    """(start line, old lines, new lines) for every hunk, parsed independently."""
    result = []
    for chunk in patch_bytes.split(b"\n@@ -")[1:]:
        lines = chunk.split(b"\n")
        start = int(lines[0].split(b",")[0])
        old, new = [], []
        for line in lines[1:]:
            if not line or line.startswith(b"---"):
                break
            tag, text = line[:1], line[1:] + b"\n"
            if tag in (b" ", b"-"):
                old.append(text)
            if tag in (b" ", b"+"):
                new.append(text)
        result.append((start, old, new))
    return result


def synthetic_oem():
    """A 620-line CRLF macro with one LF line, the L01 anchor and all hunk contexts."""
    lines = [b"# filler %d\r\n" % i for i in range(1, 621)]
    lines[4] = b"# LF-only line (mixed endings)\n"
    lines[9] = L01_OLD + b" {status}\r\n"
    for start, old, _ in hunks(F15_MACRO) + hunks(F18):
        lines[start - 1:start - 1 + len(old)] = old
    return b"".join(lines)


def edit(data, patch_bytes):
    for _, old, new in hunks(patch_bytes):
        old, new = b"".join(old), b"".join(new)
        assert data.count(old) == 1
        data = data.replace(old, new)
    return data


OEM = synthetic_oem()
F15_V = edit(OEM, F15_MACRO)
OEM_L01 = OEM.replace(L01_OLD, L01_NEW)
F15_L01 = F15_V.replace(L01_OLD, L01_NEW)
F18_OF = {name: edit(raw, F18) for name, raw in
          dict(OEM=OEM, F15=F15_V, OEM_L01=OEM_L01, F15_L01=F15_L01).items()}
VARIANTS = {sha(OEM): ("OEM", False, False), sha(F15_V): ("F15", True, False),
            sha(OEM_L01): ("OEM + L01 0.1.2", False, True),
            sha(F15_L01): ("F15 + L01 0.1.2", True, True)}
NORMAL = (sha(F15_L01), sha(F18_OF["F15_L01"]))


def prepare(raw, **kw):
    kw.setdefault("variants", VARIANTS)
    kw.setdefault("recorded", {NORMAL[0]: NORMAL[1]})
    kw.setdefault("normal", NORMAL)
    return PAUSE["prepare"](raw, f18_patch=F18, f15_macro_patch=F15_MACRO,
                            l01=(L01_OLD, L01_NEW), **kw)


@unittest.skipUnless(shutil.which("patch"), "GNU patch is required")
class F18BaselineTests(unittest.TestCase):
    def test_assets_and_real_constants(self):
        PAUSE["verify_assets"]()
        self.assertEqual(PAUSE["l01_rule"](), (L01_OLD, L01_NEW))
        self.assertEqual(len(PAUSE["VARIANTS"]), 4)
        self.assertEqual(PAUSE["RECORDED"], {
            "5404de269649eabf07d8cc85a0c1aede9651171a327d1b9d713ee6479be23219":
            "9561860cb2833583f2bb945d2fbee57bf9bf1e4baa1cd5df45dc259020c3936c"})
        bad = {path: "0" * 64 for path in PAUSE["ASSETS"]}
        with self.assertRaises(ValueError):
            PAUSE["verify_assets"](bad)

    def test_each_baseline_gets_the_identical_single_line_change(self):
        old = b"            SET_STEPPER_ENABLE STEPPER='box_stepper '{slot_sync} enable=0\r\n"
        new = b"            SET_STEPPER_ENABLE STEPPER={slot_sync} enable=0\r\n"
        for name, raw in dict(OEM=OEM, F15=F15_V, OEM_L01=OEM_L01, F15_L01=F15_L01).items():
            with self.subTest(name):
                label, patched = prepare(raw)
                self.assertEqual(label, VARIANTS[sha(raw)][0])
                self.assertEqual(patched, F18_OF[name])
                self.assertEqual(raw.replace(old, new), patched)
                self.assertEqual(len(raw), len(patched) + len(old) - len(new))

    def test_unknown_or_modified_input_refused(self):
        for raw in (OEM + b" ", F18_OF["OEM"], F18_OF["F15_L01"], OEM.replace(b"\n", b"\r\n", 1)):
            with self.assertRaises(ValueError):
                prepare(raw)

    def test_wrong_variant_flags_refused(self):
        lying = dict(VARIANTS)
        lying[sha(OEM)] = ("OEM", True, False)
        with self.assertRaises(Exception):
            prepare(OEM, variants=lying)

    def test_recorded_output_mismatch_refused(self):
        with self.assertRaises(ValueError):
            prepare(F15_L01, recorded={NORMAL[0]: "0" * 64})

    def test_anchor_mismatch_refused(self):
        with self.assertRaises(ValueError):
            prepare(OEM, normal=(NORMAL[0], "0" * 64))

    def test_klipper_parameter_parsing(self):
        parse = PAUSE["klipper_stepper"]
        self.assertEqual(parse("SET_STEPPER_ENABLE STEPPER='box_stepper 'slot2 enable=0"), "box_stepper slot2")
        self.assertEqual(parse("SET_STEPPER_ENABLE STEPPER=slot2 enable=0"), "slot2")


class ExtensionOverF18Tests(unittest.TestCase):
    """L02 0.2.1 recognizes F18 for check/rollback only; L01 still refuses it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.root, self.backup, self.core_backup = base / "root", base / "ext", base / "core"
        self.ext = runpy.run_path(str(EXT_PATH))
        self.core = runpy.run_path(str(CORE_PATH))
        real_ext, real_core = self.ext["MANIFEST"], self.ext["CORE_MANIFEST"]
        self.assertEqual(real_core, self.core["MANIFEST"])
        # Synthetic sources: each rule's old text exactly n times in a comment.
        self.original = {}
        for rel in set(real_core) | set(real_ext):
            if rel == MACRO:
                continue
            text = "# synthetic %s\nVALUE = 1\n" % rel
            for spec in (real_core.get(rel), real_ext.get(rel)):
                for old, _, n in (spec or {}).get("rules", []):
                    text += ("# %s\n" % old) * n
            self.original[rel] = text.encode()

        def applied(data, rules):
            for old, new, _ in rules:
                data = data.replace(old.encode(), new.encode())
            return data

        core, ext = {}, {}
        self.core_state = {}
        for rel, spec in real_core.items():
            raw = OEM if rel == MACRO else self.original[rel]
            out = applied(raw, spec["rules"])
            core[rel] = dict(spec, original=sha(raw), patched=sha(out))
            self.core_state[rel] = out
        self.f15_core = F15_L01
        for rel, spec in real_ext.items():
            raw = self.core_state.get(rel, self.original[rel])
            ext[rel] = dict(spec, original=sha(raw), patched=sha(applied(raw, spec["rules"])))
        g = self.ext["main"].__globals__
        g["CORE_MANIFEST"], g["MANIFEST"], g["F15_CORE_HASH"] = core, ext, sha(F15_L01)
        c = self.core["main"].__globals__
        c["MANIFEST"] = core
        c["F15_SPEC"] = dict(c["F15_SPEC"], original=sha(F15_V), patched=sha(F15_L01))

    def write_tree(self, macro, core_applied=True):
        for rel in set(self.ext["MANIFEST"]) | set(self.ext["CORE_MANIFEST"]):
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            source = self.core_state if core_applied else {}
            p.write_bytes(macro if rel == MACRO else source.get(rel, self.original[rel]))

    def state(self):
        return {rel: (self.root / rel).read_bytes()
                for rel in set(self.ext["MANIFEST"]) | {MACRO}}

    def run_helper(self, module, action, backup):
        argv = ["helper", action, "--root", str(self.root), "--backup", str(backup)]
        with patch.object(sys, "argv", argv), patch.object(os, "geteuid", return_value=0), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            module["main"]()
        return out.getvalue()

    def test_constants_match_f18_patch(self):
        old, new = PAUSE["hunk_blocks"](F18)
        self.assertEqual((self.ext["F18_ORIGINAL"], self.ext["F18_PATCHED"]), (old, new))
        self.assertEqual(self.ext["DEFAULT_BACKUP"], "/var/backups/qidi-q2-localization-0.2.0")

    def test_rollback_with_f18_keeps_f18(self):
        for name, l01_macro in (("OEM_L01", OEM_L01), ("F15_L01", F15_L01)):
            with self.subTest(name):
                shutil.rmtree(self.root, ignore_errors=True)
                shutil.rmtree(self.backup, ignore_errors=True)
                self.write_tree(l01_macro)
                baseline = self.state()
                self.run_helper(self.ext, "apply", self.backup)
                applied = self.state()
                self.assertNotEqual(applied, baseline)
                f18_macro = F18_OF[name]
                (self.root / MACRO).write_bytes(f18_macro)
                self.assertIn("+ F18", self.run_helper(self.ext, "check", self.backup))
                for action in ("apply", "dry-run"):
                    with self.assertRaisesRegex(RuntimeError, "F18 detected"):
                        self.run_helper(self.ext, action, self.backup)
                    self.assertEqual(self.state(), dict(applied, **{MACRO: f18_macro}))
                self.run_helper(self.ext, "rollback", self.backup)
                self.assertEqual(self.state(), dict(baseline, **{MACRO: f18_macro}))
                self.run_helper(self.ext, "rollback", self.backup)
                self.assertEqual(self.state(), dict(baseline, **{MACRO: f18_macro}))

    def test_without_f18_unchanged_behaviour(self):
        self.write_tree(OEM_L01)
        self.assertNotIn("F18", self.run_helper(self.ext, "check", self.backup))
        self.run_helper(self.ext, "dry-run", self.backup)
        self.run_helper(self.ext, "apply", self.backup)
        self.run_helper(self.ext, "rollback", self.backup)

    def test_inexact_f18_refused(self):
        twice = F18_OF["OEM_L01"] + b"".join(hunks(F18)[0][2])
        for macro in (F18_OF["OEM_L01"] + b" ",             # extra byte
                      F18_OF["OEM"],                        # no L01 core
                      twice,                                # hunk twice
                      F18_OF["OEM_L01"].replace(b"enable=0", b"enable=1", 1)):
            with self.subTest(macro=sha(macro)):
                self.write_tree(macro)
                with self.assertRaisesRegex(RuntimeError, "Core localization 0.1.2 not detected"):
                    self.run_helper(self.ext, "rollback", self.backup)
                self.assertFalse(self.backup.exists())

    def test_core_rollback_still_refuses_f18(self):
        self.write_tree(OEM, core_applied=False)
        self.run_helper(self.core, "apply", self.core_backup)
        self.assertEqual((self.root / MACRO).read_bytes(), OEM_L01)
        (self.root / MACRO).write_bytes(F18_OF["OEM_L01"])
        with self.assertRaisesRegex(RuntimeError, "Unknown macro checksum"):
            self.run_helper(self.core, "rollback", self.core_backup)
        self.assertEqual((self.root / MACRO).read_bytes(), F18_OF["OEM_L01"])


if __name__ == "__main__":
    unittest.main()
