#!/usr/bin/env python3
"""QIDI Q2 English Localization Extension 0.2.1 (requires 0.1.2). Only run apply/rollback while idle,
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

VERSION = "0.2.1"
CORE_MANIFEST = {'printer_data/config/klipper-macros-qd/gcode_macro.cfg': {'original': '26e1971889b196095137bf2a30a7c4887c26c877cc32aa5e6465186805253314',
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
MANIFEST = {'klipper/klippy/extras/virtual_sdcard.py': {'original': '2d230a7bc27141599283a35264d1f43edd47a2a1cc3d529f5ed72669e9ae59ae',
                                             'patched': '3689c58cf8e0feef26164a9a32031ac0e728d600203a10e121c8be0ac5129d27',
                                             'rules': [('接收到的数据:', 'Received state data:', 1)]},
 'klipper/klippy/extras/print_stats_manager.py': {'original': 'd59188120df77cd2424c8b4e6139a81822e25ea989f62de47f608c3e127670cb',
                                                  'patched': '376e8c6deba491e9b44ba037996ecc6df21a5c3296e82edd734d3e83b56678e3',
                                                  'rules': [('检查到！！错误，恢复默认状态！！',
                                                             'Error detected; restoring default status',
                                                             1)]},
 'klipper/klippy/extras/closed_loop.py': {'original': '3bfaa82e16c3737aad2673dd2623f4fcbe3100634478143cdc50615816046e45',
                                          'patched': 'f58c4151bba47894c72ed1e4d01d448125471633045cc3c3f47ae415b381dbdf',
                                          'rules': [('设置成功', 'Setting applied successfully', 1),
                                                    ('设置失败，再次发送', 'Setting failed; retrying', 1)]},
 'klipper/klippy/extras/ai_func_manager.py': {'original': 'f72c749bdbe4dfecb0b8c9ea0f343d3e63c7e7e98e55d2055136537519f3b11d',
                                              'patched': '8ceb90380923ed735d1f6dc689c05e09312b16ad97e11a06fc499f401a4e582b',
                                              'rules': [('初始化:', 'initialized:', 1),
                                                        ('收到未知错误类型', 'Received unknown error type', 1),
                                                        ('status_str = "开启" if state else "关闭"',
                                                         'status_str = "enabled" if state else "disabled"',
                                                         1),
                                                        ('检测已 {status_str}', 'detection {status_str}', 1),
                                                        ('错误: 未知的AI类型', 'Error: Unknown AI type', 1),
                                                        ('灵敏度无效:', 'Invalid sensitivity:', 1),
                                                        ('灵敏度设为:', 'sensitivity set to:', 1),
                                                        ('错误: 未知类型', 'Error: Unknown type', 1),
                                                        ('AI: 检测到炒面且开关开启，执行暂停',
                                                         'AI: Spaghetti detected and detection enabled; '
                                                         'pausing print',
                                                         1)]},
 'klipper/klippy/extras/smart_output_pin.py': {'original': 'e135b83876cc4b903db3c4217e7e1028063275a8802145991cb2ffacf663ccf9',
                                               'patched': '980fad9bc78725ab7dc3f7a4316ef26c871c88c4ff965f21358d8c40f518bc99',
                                               'rules': [('该智能输出引脚:{self.short_name}, 没有特殊实现',
                                                          'Smart output pin {self.short_name} has no special '
                                                          'implementation',
                                                          1),
                                                         ('加载了空调的智能管理',
                                                          'Loaded smart management for the polar cooler',
                                                          1),
                                                         ('加载了蜂鸣器的智能管理',
                                                          'Loaded smart management for the beeper',
                                                          1),
                                                         ('加载了灯箱光的智能管理',
                                                          'Loaded smart management for the case light',
                                                          1)]},
 'klipper/klippy/extras/color_feeder.py': {'original': '0666bdd8653a89227cf7c525b4f93799a177da210e740b28034949b94afd3028',
                                           'patched': 'ebe4862a155dfee7ba1946b548ce93b8ee7542913194154954fae7773e1cfc9b',
                                           'rules': [('文件 {filename} 不存在。',
                                                      'File {filename} does not exist.',
                                                      1)]},
 'klipper/klippy/extras/probe.py': {'original': 'd4fc965febc015f59f48eaa310a4d60077868753bd2743f5de7cd333785ab6c7',
                                    'patched': '7592b271d4a257ef4bb998d5c2cf8ef9ea4b1e724c8743b1f2644d8ab2b01e22',
                                    'rules': [('没开启pei检测', 'PEI detection is not enabled', 1)]},
 'moonraker/moonraker/components/dbus_manager.py': {'original': '09df6a02a11f91ea49b38c57058b5b7db19b4d8552cf03a3cf3fe9da6eef15c1',
                                                    'patched': '7303f110c608768b96a4fb0507c7f9ab35324307ad74aedc264412e6ff6dea6e',
                                                    'rules': [('发送信号失败', 'Failed to send signal', 1)]},
 'moonraker/moonraker/components/database.py': {'original': 'f8e299d6873f2e02c57a8ae8b39e81a363528ef2fa8ad9ebf065b622dc96670f',
                                                'patched': 'e5271326b17109b96778c1ec269e25f176b49edfd3deb79e413104f4f88c039a',
                                                'rules': [('读取cpuinfo文件时出错:', 'Error reading cpuinfo:', 1),
                                                          ('发送封包到 Klipper，长度:',
                                                           'Sending state packet to Klipper, length:',
                                                           1)]},
 'moonraker/moonraker/components/klippy_apis.py': {'original': 'abb2e197aee5b3963c28dde51723fb0da81ccb29c9c6e65d090148df7a1bcd40',
                                                   'patched': 'd2b3d7b22608b48a213aad95e90f6b4bc9a83cb309d7311102668ab2f0e92846',
                                                   'rules': [('任务 {uid} 被拒绝：已有任务正在运行',
                                                              'Task {uid} rejected: another task is already '
                                                              'running',
                                                              1),
                                                             ('收到下载打印请求:',
                                                              'Received download-and-print request:',
                                                              1),
                                                             ('清理缓存项 {item} 失败:',
                                                              'Failed to clean cache item {item}:',
                                                              1),
                                                             ('缓存目录 {upload_dir} 已就绪',
                                                              'Cache directory {upload_dir} is ready',
                                                              1),
                                                             ('开始下载文件, 总大小:',
                                                              'Starting file download, total size:',
                                                              1),
                                                             ('下载完成并保存至:',
                                                              'Download completed and saved to:',
                                                              1),
                                                             ('准备触发打印任务:',
                                                              'Preparing to start print job:',
                                                              1),
                                                             ('任务 {uid} 已成功下发给 Klippy',
                                                              'Task {uid} successfully submitted to Klippy',
                                                              1),
                                                             ('任务 {uid} 执行异常:', 'Task {uid} failed:', 1)]}}
DEFAULT_BACKUP = "/var/backups/qidi-q2-localization-0.2.0"
MACRO = 'printer_data/config/klipper-macros-qd/gcode_macro.cfg'
F15_CORE_HASH = '5404de269649eabf07d8cc85a0c1aede9651171a327d1b9d713ee6479be23219'
# 0.2.1: L02 never changes the macro; it only checks it for L01. F18 changes one
# PAUSE line there. These are its exact hunk lines (patches/pause/F18.patch).
F18_HUNK_CONTEXT = (b'        SET_STEPPER_ENABLE STEPPER=extruder enable=0\r\n'
                    b'        {% set slot_sync = printer.save_variables.variables.slot_sync|default("slot-1") %}\r\n'
                    b"        {% if printer['box_stepper ' ~ slot_sync] %}\r\n")
F18_HUNK_TAIL = b'        {% endif %}\r\n    {% endif %}\r\n\r\n'
F18_ORIGINAL = (F18_HUNK_CONTEXT
                + b"            SET_STEPPER_ENABLE STEPPER='box_stepper '{slot_sync} enable=0\r\n"
                + F18_HUNK_TAIL)
F18_PATCHED = (F18_HUNK_CONTEXT
               + b"            SET_STEPPER_ENABLE STEPPER={slot_sync} enable=0\r\n"
               + F18_HUNK_TAIL)
F18_ACTIONS = ("check", "rollback")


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


def select_variant(root, action):
    macro = read_regular(safe_path(root, MACRO))
    h = digest(macro)
    f18 = False
    if h not in (CORE_MANIFEST[MACRO]["patched"], F15_CORE_HASH):
        # Accept F18 only if reverting exactly its hunk restores a known L01 macro.
        if macro.count(F18_PATCHED) == 1 and macro.count(F18_ORIGINAL) == 0:
            reverted = digest(macro.replace(F18_PATCHED, F18_ORIGINAL))
            if reverted in (CORE_MANIFEST[MACRO]["patched"], F15_CORE_HASH):
                h, f18 = reverted, True
    if h == CORE_MANIFEST[MACRO]["patched"]:
        variant = "OEM + core localization 0.1.2"
    elif h == F15_CORE_HASH:
        variant = "F15 + core localization 0.1.2"
    else:
        raise RuntimeError("Core localization 0.1.2 not detected (macro SHA-256: "
                           + h + "); no source files changed")
    for rel, spec in CORE_MANIFEST.items():
        if rel == MACRO or rel in MANIFEST:
            continue
        if digest(read_regular(safe_path(root, rel))) != spec["patched"]:
            raise RuntimeError("Core prerequisite mismatch: " + rel)
    if f18:
        variant += " + F18"
        if action not in F18_ACTIONS:
            raise RuntimeError("F18 detected in the macro; only check and rollback are "
                               "supported over F18. Roll back F18 before " + action
                               + "; no source files changed")
    return variant, MANIFEST, DEFAULT_BACKUP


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
    ap = argparse.ArgumentParser(description="QIDI Q2 English Localization Extension " + VERSION)
    ap.add_argument("action", choices=["check", "dry-run", "apply", "rollback"])
    ap.add_argument("--root", default="/home/qidi")
    ap.add_argument("--backup", help="Override the extension backup directory")
    ap.add_argument("--version", action="version", version=VERSION)
    args = ap.parse_args()
    root = Path(args.root).resolve()
    variant, manifest, default_backup = select_variant(root, args.action)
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
