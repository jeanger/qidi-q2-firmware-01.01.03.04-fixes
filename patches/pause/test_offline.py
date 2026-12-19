"""Offline F18 check for a private copy of one supported gcode_macro.cfg variant.

F18 changes one PAUSE line. It is independent of F15 and L01, but the only
recorded patched hash (9561860...) belongs to the F15 + L01 0.1.2 macro. For the
other three published baselines this runner derives the patched hash and anchors
it: the F15 macro hunks and the L01 macro rule (both hash-verified repository
files) are applied to the result, which must reproduce the recorded hash exactly.
No printer access; the input file is never modified.
"""
from pathlib import Path
from hashlib import sha256
import runpy
import shlex
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent

F18_PATCH = ROOT / "F18.patch"
F15_PATCH = REPO / "z-offset" / "F15.patch"
L01_HELPER = REPO / "localization" / "qidi-q2-localization-0.1.2.py"
ASSETS = {
    F18_PATCH: "07c32934c0d7b596092f54c6601d4d5db0906bb3c690012d3d52e635faa20529",
    F15_PATCH: "7f54433f3865f1971bf05f2a2759f359bd6311737accd2d83883ec16fe6b4cbf",
    L01_HELPER: "0d39e2a21f7a4344bc1a0ae8d47c0bb00e74a44f0a91341a6404c0396d24e5e3",
}

# Published macro baselines: SHA-256 -> (label, has F15, has L01 0.1.2).
VARIANTS = {
    "26e1971889b196095137bf2a30a7c4887c26c877cc32aa5e6465186805253314": ("Audited base (F04)", False, False),
    "c3a70d58daab8a4eccf7bdd329a7b090d87c3dc16e344da7b0d78e25da12875c": ("F15 (with F04)", True, False),
    "8c0fdcdbe43066175cb15a377a89979e4e078533f5cad0f117bef102025ec53d": ("Audited base (F04) + L01 0.1.2", False, True),
    "5404de269649eabf07d8cc85a0c1aede9651171a327d1b9d713ee6479be23219": ("F15 (with F04) + L01 0.1.2", True, True),
}
# Every baseline normalized through F15 and L01 must equal NORMAL_INPUT,
# and every F18 result normalized the same way must equal NORMAL_OUTPUT.
NORMAL_INPUT = "5404de269649eabf07d8cc85a0c1aede9651171a327d1b9d713ee6479be23219"
NORMAL_OUTPUT = "9561860cb2833583f2bb945d2fbee57bf9bf1e4baa1cd5df45dc259020c3936c"
# Output hashes recorded from an actual F18 preparation.
RECORDED = {NORMAL_INPUT: NORMAL_OUTPUT}

OLD_LINE = b"SET_STEPPER_ENABLE STEPPER='box_stepper '{slot_sync} enable=0"
NEW_LINE = b"SET_STEPPER_ENABLE STEPPER={slot_sync} enable=0"


def digest(data):
    return sha256(data).hexdigest()


def verify_assets(assets=None):
    for path, expected in (assets or ASSETS).items():
        if digest(path.read_bytes()) != expected:
            raise ValueError("Unexpected SHA-256: " + str(path))


def hunk_blocks(patch_bytes):
    """Old and new text of a single-hunk patch, with original line endings."""
    lines = patch_bytes.split(b"\n")
    start = next(i for i, line in enumerate(lines) if line.startswith(b"@@"))
    old, new = [], []
    for line in lines[start + 1:]:
        if not line:
            continue
        tag, text = line[:1], line[1:] + b"\n"
        if tag in (b" ", b"-"):
            old.append(text)
        if tag in (b" ", b"+"):
            new.append(text)
    return b"".join(old), b"".join(new)


def l01_rule():
    rules = runpy.run_path(str(L01_HELPER))["MANIFEST"][
        "printer_data/config/klipper-macros-qd/gcode_macro.cfg"]["rules"]
    if len(rules) != 1 or rules[0][2] != 1:
        raise ValueError("Unexpected L01 macro rule")
    old, new, _ = rules[0]
    return old.encode(), new.encode()


def run_patch(data, patch_bytes, reverse=False):
    with tempfile.TemporaryDirectory() as work:
        target = Path(work) / "gcode_macro.cfg"
        target.write_bytes(data)
        command = ["patch", "--binary", "--batch", "--fuzz=0", "-p1",
                   "--reverse" if reverse else "--forward"]
        subprocess.run(command, input=patch_bytes, cwd=work, check=True,
                       stdout=subprocess.DEVNULL)
        if list(Path(work).iterdir()) != [target]:
            raise ValueError("Unexpected patch side files")
        return target.read_bytes()


def replace_once(data, old, new):
    if data.count(old) != 1 or data.count(new) != 0:
        raise ValueError("Expected exactly one replacement anchor")
    return data.replace(old, new)


def normalize(data, has_f15, has_l01, f15_macro_patch, l01):
    """Map a macro of any variant to the F15 + L01 0.1.2 variant."""
    l01_old, l01_new = l01
    if has_l01:
        data = replace_once(data, l01_new, l01_old)
    if not has_f15:
        data = run_patch(data, f15_macro_patch)
    return replace_once(data, l01_old, l01_new)


def prepare(raw, variants=None, recorded=None, normal=(NORMAL_INPUT, NORMAL_OUTPUT),
            f18_patch=None, f15_macro_patch=None, l01=None):
    """Return (label, patched bytes). Raises on any mismatch."""
    variants = VARIANTS if variants is None else variants
    recorded = RECORDED if recorded is None else recorded
    if f18_patch is None:
        f18_patch = F18_PATCH.read_bytes()
    if f15_macro_patch is None:
        f15 = F15_PATCH.read_bytes()
        f15_macro_patch = f15[f15.index(b"--- a/gcode_macro.cfg"):]
    if l01 is None:
        l01 = l01_rule()
    source = digest(raw)
    if source not in variants:
        raise ValueError("Unsupported source hash; do not apply this patch")
    label, has_f15, has_l01 = variants[source]
    patched = run_patch(raw, f18_patch)
    old_block, new_block = hunk_blocks(f18_patch)
    if raw.count(old_block) != 1 or raw.replace(old_block, new_block) != patched:
        raise ValueError("F18 changed more than its single PAUSE line")
    if run_patch(patched, f18_patch, reverse=True) != raw:
        raise ValueError("Reverse patch did not restore the input")
    if digest(normalize(raw, has_f15, has_l01, f15_macro_patch, l01)) != normal[0]:
        raise ValueError("Input does not map to the recorded F15 + L01 baseline")
    if digest(normalize(patched, has_f15, has_l01, f15_macro_patch, l01)) != normal[1]:
        raise ValueError("Output does not map to the recorded F18 result")
    if source in recorded and digest(patched) != recorded[source]:
        raise ValueError("Patched SHA-256 differs from the recorded value")
    return label, patched


def klipper_stepper(command):
    """Parse an extended command line like Klipper's gcode.py (shlex, #; comments)."""
    s = shlex.shlex(command.split(None, 1)[1], posix=True)
    s.whitespace_split = True
    s.commenters = "#;"
    params = {k.upper(): v for k, v in (x.split("=", 1) for x in s)}
    return params["STEPPER"]


def render_checks(before_raw, after_raw):
    from jinja2 import Environment
    env = Environment(variable_start_string="{", variable_end_string="}")

    def template(raw):
        macro = raw.decode().split("[gcode_macro PAUSE]", 1)[1].split("[gcode_macro RESUME_PRINT]", 1)[0]
        return env.from_string(macro.split("gcode:", 1)[1])

    before, after = template(before_raw), template(after_raw)

    def render(t, slot, paused=False, wipe=0, box=True):
        variables = dict(box_count=int(box), enable_box=int(box))
        if slot is not None:
            variables["slot_sync"] = slot
        p = {
            "pause_resume": {"is_paused": paused},
            "extruder": {"target": 240, "can_extrude": True},
            "fan_generic cooling_fan": {"speed": 0.3},
            "heater_generic chamber": {"target": 0},
            "save_variables": {"variables": variables},
            "box_extras": {"online": True} if box else {},
            "toolhead": {"homed_axes": "xyz"},
            "gcode_move": {"position": {"z": 20}},
            "gcode_macro PRINTER_PARAM": {"max_z_position": 270, "clear_x_position": 85, "clear_y_position": 287},
        }
        if box:
            for i in range(4):
                p[f"box_stepper slot{i}"] = {"runout_button": 0}
        return t.render(printer=p, params={"W": wipe})

    for i in range(4):
        slot = f"slot{i}"
        for wipe in (0, 1):
            x, y = [render(t, slot, wipe=wipe) for t in (before, after)]
            original = f"SET_STEPPER_ENABLE STEPPER='box_stepper '{slot} enable=0"
            patched = f"SET_STEPPER_ENABLE STEPPER={slot} enable=0"
            if x.count(original) != 1 or x.replace(original, patched) != y:
                raise ValueError("Unexpected PAUSE rendering for " + slot)
            if klipper_stepper(original) != "box_stepper " + slot or klipper_stepper(patched) != slot:
                raise ValueError("Unexpected Klipper parameter parsing for " + slot)
        print(f"PASS: {slot}, wipe off/on; Klipper-style parsing yields stepper {slot}")
    for name, kwargs in [
        ("already paused", dict(slot="slot2", paused=True)),
        ("missing slot in mock", dict(slot=None)),
        ("slot16 absent in mock", dict(slot="slot16")),
        ("no box in mock", dict(slot=None, box=False)),
    ]:
        if render(before, **kwargs) != render(after, **kwargs):
            raise ValueError("Unexpected rendering difference: " + name)
        print("PASS:", name)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: test_offline.py /path/to/private/gcode_macro.cfg")
    try:
        verify_assets()
        raw = Path(sys.argv[1]).read_bytes()
        label, patched = prepare(raw)
        print(f"PASS: {label} baseline; exact single replacement; all other bytes preserved")
        print("PASS: input and output map to the recorded F15 + L01 hashes")
        render_checks(raw, patched)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Refused: {exc}")
    source = digest(raw)
    print("Input SHA-256:  ", source)
    print("Patched SHA-256:", digest(patched),
          "(recorded)" if source in RECORDED else "(derived for this baseline; compare your prepared copy)")
    print("Synthetic Jinja rendering only; no printer, motion, heater, or error recovery tested.")


if __name__ == "__main__":
    main()
