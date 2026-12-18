#!/usr/bin/env python3
"""QIDI Q2 English Localization 0.1.2. Only run apply/rollback while idle,
with Klipper and Moonraker stopped. No external dependencies.
"""
import argparse
import difflib
import hashlib
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import time
import sys

VERSION = "0.1.2"
MANIFEST = {'printer_data/config/klipper-macros-qd/gcode_macro.cfg': {'original': '26e1971889b196095137bf2a30a7c4887c26c877cc32aa5e6465186805253314',
                                                           'patched': '8c0fdcdbe43066175cb15a377a89979e4e078533f5cad0f117bef102025ec53d',
                                                           'rules': [('SMART_STATUS 状态更新:',
                                                                      'SMART_STATUS Status updated:',
                                                                      1)]},
 'klipper/klippy/extras/smart_output_pin.py': {'original': '685bc3e031ba8cca187f6fbc18551722ad965a943a322728ed6eea118852951b',
                                               'patched': 'e135b83876cc4b903db3c4217e7e1028063275a8802145991cb2ffacf663ccf9',
                                               'rules': [("照明同步: SCREEN={'亮' if screen else '熄'}",
                                                          "Lighting sync: SCREEN={'ON' if screen else 'OFF'}",
                                                          1)]},
 'klipper/klippy/extras/ai_func_manager.py': {'original': '67c07e37b6d8bd0cb04964e55a2309dd5b3eb5ace1f49dfee3636b102e6697e1',
                                              'patched': 'f72c749bdbe4dfecb0b8c9ea0f343d3e63c7e7e98e55d2055136537519f3b11d',
                                              'rules': [('AI 状态更新:', 'AI status updated:', 1)]},
 'klipper/klippy/extras/d_bus_service_manager.py': {'original': '55687c0168052d82bdb14848a17a8aa4ac98cebf349600eef2cc9ba6ee80cd0a',
                                                    'patched': '2d5ab70bbd2c2aacb81f44918bc78ff229b1d31ce919a8947b9233e17d31db36',
                                                    'rules': [('服务在线上，收到消息{d}',
                                                               'Service is online, received message: {d}',
                                                               1)]},
 'moonraker/moonraker/components/dbus_manager.py': {'original': 'd7106eee5a1728534272e12d3482e091a7c8143306c9bc6d6b8fc59f40720de5',
                                                    'patched': '09df6a02a11f91ea49b38c57058b5b7db19b4d8552cf03a3cf3fe9da6eef15c1',
                                                    'rules': [('服务在线上，收到消息{d}',
                                                               'Service is online, received message: {d}',
                                                               1)]},
 'moonraker/moonraker/components/database.py': {'original': '896fcbf3bed284bcf774f389ac4041bd6a081a57d8c97592695cc451453cfabb',
                                                'patched': 'f8e299d6873f2e02c57a8ae8b39e81a363528ef2fa8ad9ebf065b622dc96670f',
                                                'rules': [('logging.info("任务取消")',
                                                           'logging.info("Job cancelled")',
                                                           2),
                                                          ('logging.info("任务完成")',
                                                           'logging.info("Job completed")',
                                                           1),
                                                          ('logging.info("任务错误")',
                                                           'logging.info("Job failed")',
                                                           1)]}}
# Reuse the original backup location for compatibility with 0.1.0.
DEFAULT_BACKUP = "/var/backups/qidi-q2-localization-0.1.0"
F15_BACKUP = "/var/backups/qidi-q2-localization-f15"
MACRO = "printer_data/config/klipper-macros-qd/gcode_macro.cfg"
F15_SPEC = {
    "original": "c3a70d58daab8a4eccf7bdd329a7b090d87c3dc16e344da7b0d78e25da12875c",
    "patched": "5404de269649eabf07d8cc85a0c1aede9651171a327d1b9d713ee6479be23219",
    "rules": MANIFEST[MACRO]["rules"],
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe_path(base, rel):
    p = base
    for part in Path(rel).parts:
        p = p / part
        if p.is_symlink():
            raise RuntimeError("Unexpected symbolic link: " + str(p))
    return p


def read_regular(p):
    if not stat.S_ISREG(p.lstat().st_mode):
        raise RuntimeError("Not a regular file: " + str(p))
    return p.read_bytes()


def sync_dir(p):
    fd = os.open(str(p), os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic_write(path, data, reference, fresh_mtime):
    st = reference.stat()
    fd, name = tempfile.mkstemp(prefix=".q2-localize-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.chown(name, st.st_uid, st.st_gid)
            shutil.copystat(reference, name)
            if fresh_mtime:
                now = time.time_ns()
                if now // 1000000000 == st.st_mtime_ns // 1000000000:
                    now += 1000000000
                os.utime(name, ns=(st.st_atime_ns, now))
            os.fsync(f.fileno())
        os.replace(name, str(path))
        sync_dir(path.parent)
        if read_regular(path) != data:
            raise RuntimeError("Read-back verification failed: " + str(path))
    finally:
        if os.path.lexists(name):
            os.unlink(name)


def cache_files(path):
    if path.suffix != ".py":
        return []
    cache = path.parent / "__pycache__"
    if cache.is_symlink():
        raise RuntimeError("Unexpected cache directory symlink: " + str(cache))
    files = [path.with_suffix(".pyc"), path.with_suffix(".pyo")]
    if cache.exists():
        if not cache.is_dir():
            raise RuntimeError("Unexpected cache directory: " + str(cache))
        # Match only this exact module; e.g. smart_output_pin.cpython-311.pyc.
        files.extend(p for p in cache.iterdir()
                     if p.name.startswith(path.stem + ".")
                     and p.suffix in (".pyc", ".pyo")
                     and p.name[len(path.stem)+1:].split(".")[0].startswith(("cpython-", "pypy")))
    result = []
    for p in files:
        if p.is_symlink():
            raise RuntimeError("Unexpected cache symlink: " + str(p))
        if p.exists():
            if not p.is_file():
                raise RuntimeError("Unexpected cache entry: " + str(p))
            result.append(p)
    return result


def invalidate_caches(paths):
    removed = 0
    for source in paths:
        for p in cache_files(source):
            p.unlink()
            sync_dir(p.parent)
            removed += 1
    return removed


def verified_backup(dest, spec):
    data = read_regular(dest)
    if digest(data) != spec["original"]:
        raise RuntimeError("Invalid backup: " + str(dest))
    return data


def select_variant(root):
    h = digest(read_regular(safe_path(root, MACRO)))
    if h in (MANIFEST[MACRO]["original"], MANIFEST[MACRO]["patched"]):
        return "OEM", MANIFEST, DEFAULT_BACKUP
    if h in (F15_SPEC["original"], F15_SPEC["patched"]):
        manifest = dict(MANIFEST)
        manifest[MACRO] = F15_SPEC
        return "F15 macro baseline", manifest, F15_BACKUP
    raise RuntimeError("Unknown macro checksum: " + h + "; no source files changed")


def prepare(root, backup, action, manifest):
    entries = []
    for rel, spec in manifest.items():
        p = safe_path(root, rel)
        a = read_regular(p)
        h = digest(a)
        if h not in (spec["original"], spec["patched"]):
            raise RuntimeError("Hash mismatch: " + rel + "; no source files changed")
        original = h == spec["original"]
        dest = safe_path(backup, rel)
        saved = verified_backup(dest, spec) if dest.exists() else None
        if not original and saved is None:
            raise RuntimeError("Patched file has no verified backup: " + rel)
        print(("original" if original else "patched"), rel,
              "[backup verified]" if saved is not None else "[no backup yet]")
        b = a
        if action == "rollback" and not original:
            b = saved
        elif action != "rollback" and original:
            for old, new, n in spec["rules"]:
                if b.count(old.encode()) != n:
                    raise RuntimeError("Unexpected replacement count: " + rel)
                b = b.replace(old.encode(), new.encode())
            if digest(b) != spec["patched"]:
                raise RuntimeError("Unexpected patched hash: " + rel)
        if p.suffix == ".py":
            compile(b, str(p), "exec")
            cache_files(p)
        entries.append((rel, p, dest, a, b, spec))
    return entries


def require_stopped(root):
    # The normal printer path must never be patched with either service active.
    # Alternative roots are for offline firmware testing.
    if root != Path("/home/qidi").resolve():
        return
    for service in ("klipper.service", "moonraker.service"):
        result = subprocess.run(
            ["systemctl", "show", "--property=ActiveState", "--value", service],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True, check=True)
        if result.stdout.strip() != "inactive":
            raise RuntimeError("Stop " + service + " first; ensure printer is idle.")


def main():
    ap = argparse.ArgumentParser(description="QIDI Q2 English Localization " + VERSION)
    ap.add_argument("action", choices=["check", "dry-run", "apply", "rollback"])
    ap.add_argument("--root", default="/home/qidi")
    ap.add_argument("--backup", help="Override the detected variant-specific backup directory")
    ap.add_argument("--version", action="version", version=VERSION)
    args = ap.parse_args()
    root = Path(args.root).resolve()
    variant, manifest, default_backup = select_variant(root)
    backup = Path(args.backup or default_backup).absolute()
    print("Detected variant:", variant)
    print("Backup:", backup)
    if backup.is_symlink():
        raise RuntimeError("Unexpected backup directory symlink")
    backup = backup.resolve()
    if args.action in ("apply", "rollback") and os.geteuid() != 0:
        raise RuntimeError("Run as root, only while idle with both services stopped.")
    if args.action in ("apply", "rollback"):
        require_stopped(root)
    entries = prepare(root, backup, args.action, manifest)
    if args.action == "dry-run":
        for rel, p, dest, a, b, spec in entries:
            if a != b:
                print("".join(difflib.unified_diff(
                    a.decode().splitlines(True), b.decode().splitlines(True),
                    fromfile="a/"+rel, tofile="b/"+rel)), end="")
    if args.action not in ("apply", "rollback"):
        return
    if args.action == "apply":
        # Complete and verify every backup before replacing any source.
        backup.mkdir(mode=0o700, parents=True, exist_ok=True)
        for rel, p, dest, a, b, spec in entries:
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists():
                if digest(a) != spec["original"]:
                    raise RuntimeError("Cannot back up non-original file: " + rel)
                safe_path(backup, rel)
                atomic_write(dest, a, p, fresh_mtime=False)
            verified_backup(dest, spec)
        # Sync directory entries for newly created nested backup directories.
        dirs = {backup.parent, backup}
        for rel, p, dest, a, b, spec in entries:
            d = dest.parent
            while d != backup:
                dirs.add(d)
                d = d.parent
        for d in sorted(dirs, key=lambda x: -len(x.parts)):
            sync_dir(d)
    require_stopped(root)
    changed = []
    paths = [p for rel,p,dest,a,b,spec in entries]
    try:
        for rel, p, dest, a, b, spec in entries:
            if read_regular(p) != a:
                raise RuntimeError("File changed during operation: " + rel)
            if a == b:
                continue
            changed.append((p, a, b))
            atomic_write(p, b, p, fresh_mtime=True)
        # Also invalidate caches on repeat apply/rollback (e.g. after 0.1.0).
        removed = invalidate_caches(paths)
        for rel, p, dest, a, b, spec in entries:
            if digest(read_regular(p)) != digest(b):
                raise RuntimeError("Final verification failed: " + rel)
            if args.action == "apply" or dest.exists():
                verified_backup(dest, spec)
    except (Exception, KeyboardInterrupt):
        errors = []
        for p, a, b in reversed(changed):
            try:
                current = read_regular(p)
                if current == b:
                    atomic_write(p, a, p, fresh_mtime=True)
                elif current != a:
                    raise RuntimeError("Unexpected concurrent modification")
            except Exception as exc:
                errors.append(str(p) + ": " + str(exc))
        try:
            invalidate_caches(paths)
        except Exception as exc:
            errors.append("Cache cleanup: " + str(exc))
        if errors:
            print("RECOVERY INCOMPLETE; leave services stopped:", file=sys.stderr)
            for e in errors:
                print(e, file=sys.stderr)
        else:
            print("Operation failed; modified sources restored.", file=sys.stderr)
        raise
    print("Changed files:", len(changed))
    print("Removed module bytecode caches:", removed)
    print("SHA-256 verification passed.")
    print("Start Klipper and Moonraker manually when printer is idle.")


if __name__ == "__main__":
    try:
        main()
    except (Exception, KeyboardInterrupt) as exc:
        print("ERROR:", str(exc), file=sys.stderr)
        sys.exit(1)
