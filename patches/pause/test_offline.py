from pathlib import Path
from hashlib import sha256
import sys
import subprocess
import tempfile
from jinja2 import Environment

root = Path(__file__).resolve().parent
if len(sys.argv) != 2:
    raise SystemExit("Usage: test_offline.py /path/to/private/gcode_macro.cfg")
a = Path(sys.argv[1]).read_bytes()
if sha256(a).hexdigest() != "5404de269649eabf07d8cc85a0c1aede9651171a327d1b9d713ee6479be23219":
    raise SystemExit("Unsupported source hash; do not apply this patch")
with tempfile.TemporaryDirectory() as work:
    p = Path(work) / "gcode_macro.cfg"
    p.write_bytes(a)
    subprocess.run(["patch", "--binary", "--batch", "--forward", "--fuzz=0",
                    "-p1", "-i", str(root / "F18.patch")],
                   cwd=work, check=True)
    b = p.read_bytes()
assert sha256(b).hexdigest() == "9561860cb2833583f2bb945d2fbee57bf9bf1e4baa1cd5df45dc259020c3936c"
old = b"SET_STEPPER_ENABLE STEPPER='box_stepper '{slot_sync} enable=0"
new = b"SET_STEPPER_ENABLE STEPPER={slot_sync} enable=0"
assert sha256(a).hexdigest() == "5404de269649eabf07d8cc85a0c1aede9651171a327d1b9d713ee6479be23219"
assert a.count(old) == 1 and a.replace(old, new) == b
assert b.replace(new, old) == a
print("PASS: exact single replacement; all other bytes preserved")
env = Environment(variable_start_string="{", variable_end_string="}")
def template(raw):
    macro = raw.decode().split("[gcode_macro PAUSE]", 1)[1].split("[gcode_macro RESUME_PRINT]", 1)[0]
    return env.from_string(macro.split("gcode:", 1)[1])
before, after = template(a), template(b)
def render(template, slot, paused=False, wipe=0, box=True):
    vars = dict(box_count=int(box), enable_box=int(box))
    if slot is not None:
        vars["slot_sync"] = slot
    p = {
        "pause_resume": {"is_paused": paused},
        "extruder": {"target": 240, "can_extrude": True},
        "fan_generic cooling_fan": {"speed": 0.3},
        "heater_generic chamber": {"target": 0},
        "save_variables": {"variables": vars},
        "box_extras": {"online": True} if box else {},
        "toolhead": {"homed_axes": "xyz"},
        "gcode_move": {"position": {"z": 20}},
        "gcode_macro PRINTER_PARAM": {"max_z_position": 270, "clear_x_position": 85, "clear_y_position": 287},
    }
    if box:
        for i in range(4):
            p[f"box_stepper slot{i}"] = {"runout_button": 0}
    return template.render(printer=p, params={"W": wipe})
for i in range(4):
    slot = f"slot{i}"
    for wipe in (0, 1):
        x, y = [render(t, slot, wipe=wipe) for t in (before, after)]
        original = f"SET_STEPPER_ENABLE STEPPER='box_stepper '{slot} enable=0"
        patched = f"SET_STEPPER_ENABLE STEPPER={slot} enable=0"
        assert x.count(original) == 1
        assert x.replace(original, patched) == y
    print(f"PASS: {slot}, wipe off/on")
for name, kwargs in [
    ("already paused", dict(slot="slot2", paused=True)),
    ("missing slot in mock", dict(slot=None)),
    ("slot16 absent in mock", dict(slot="slot16")),
    ("no box in mock", dict(slot=None, box=False)),
]:
    x, y = [render(t, **kwargs) for t in (before, after)]
    assert x == y
    print("PASS:", name)
print("Synthetic Jinja rendering only; no printer, motion, heater, or error recovery tested.")
