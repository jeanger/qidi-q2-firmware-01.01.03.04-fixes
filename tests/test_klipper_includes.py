"""Offline checks for the snippets. These tests never contact a printer."""
import unittest
from configparser import ConfigParser
from pathlib import Path

try:
    import jinja2
except ModuleNotFoundError as exc:
    if exc.name != "jinja2":
        raise
    jinja2 = None

SNIPPETS = Path(__file__).resolve().parents[1] / "patches" / "klipper"


def load(name):
    config = ConfigParser(interpolation=None)
    config.read_string((SNIPPETS / name).read_text(encoding="utf-8"))
    return {section: dict(config[section]) for section in config.sections()}


class IncludeTests(unittest.TestCase):
    def test_motion_changes_are_separate(self):
        motion = load("q2_m204.cfg")
        self.assertEqual(list(motion), ["gcode_macro M204"])
        macro = motion["gcode_macro M204"]
        self.assertEqual(set(macro), {"gcode", "rename_existing"})
        self.assertEqual(macro["rename_existing"], "M99204")
        self.assertEqual(load("q2_accel_6000.cfg"), {"printer": {"max_accel": "6000"}})

    def test_only_observed_sensors(self):
        self.assertEqual(load("q2_temperatures.cfg"), {
            "temperature_sensor Host_CPU": {"sensor_type": "temperature_host"},
            "temperature_sensor Toolhead_MCU": {
                "sensor_type": "temperature_mcu", "sensor_mcu": "THR"
            },
        })

    @unittest.skipUnless(jinja2, "Install Jinja2 on the test PC for macro rendering")
    def test_m204_rendering(self):
        env = jinja2.Environment(variable_start_string="{", variable_end_string="}",
                                 undefined=jinja2.StrictUndefined)
        macro = env.from_string(load("q2_m204.cfg")["gcode_macro M204"]["gcode"])
        trial = int(load("q2_accel_6000.cfg")["printer"]["max_accel"])
        # Inputs are already tokenized. None means no G-code should be emitted.
        cases = [
            ({}, None), ({"R": "500"}, None),
            ({"P": "4000"}, 4000), ({"T": "8000"}, 8000),
            ({"P": "3000", "T": "5000"}, 3000),
            ({"P": "4500", "T": "2000"}, 2000),
            ({"S": "20000"}, 20000), ({"S": "3000"}, 3000),
            ({"S": "10000"}, 10000), ({"P": "12000", "T": "15000"}, 12000),
            ({"S": "6000"}, 6000), ({"S": "25000"}, 25000),
            ({"S": "1000", "P": "3000", "T": "5000"}, 1000),
            ({"S": "3000.5"}, 3000.5), ({"S": "0"}, None),
            ({"T": "-1"}, None), ({"P": "bad"}, None), ({"S": "inf"}, None),
            ({"P": "2000", "T": "NaN"}, None), ({"P": "inf", "T": "1000"}, None),
            ({"P": "20", "T": "0"}, None), ({"S": "", "T": "3000"}, None),
            ({"P": "2000", "T": "bad"}, None),
        ]
        for ceiling in (20000, trial):
            printer = {"configfile": {"settings": {"printer": {"max_accel": ceiling}}}}
            for params, request in cases:
                with self.subTest(ceiling=ceiling, params=params):
                    result = macro.render(printer=printer, params=params)
                    commands = [s.strip() for s in result.splitlines() if s.strip()]
                    expected = []
                    if request is not None:
                        accel = float(min(ceiling, request))
                        expected = [f"SET_VELOCITY_LIMIT ACCEL={accel}",
                                    f"SET_VELOCITY_LIMIT ACCEL_TO_DECEL={accel / 2}"]
                    self.assertEqual(commands, expected)
