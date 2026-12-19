#!/usr/bin/env python3
"""Read-only local Moonraker polling for F19; never sends G-code."""
import argparse
import json
import time
from urllib.request import urlopen
from urllib.parse import urlencode

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--slot", type=int, choices=range(16), default=2)
    args = parser.parse_args()
    fields = {
        "print_stats": "state",
        "motion_report": "live_extruder_velocity,live_position",
        "extruder": "temperature,target",
        "stepper_enable": "",
        "box_extras": "buffer,loaded_slot,last_load_slot,is_tool_change",
        f"box_stepper slot{args.slot}": "",
        "multi_color_controller": "operation,task",
        "filament_switch_sensor filament_switch_sensor": "",
        "heater_generic chamber": "temperature",
        "heater_fan hotend_fan": "speed,rpm",
        "save_variables": "variables",
    }
    url = "http://127.0.0.1:7125/printer/objects/query?" + urlencode(fields)
    try:
        while True:
            try:
                with urlopen(url, timeout=5) as r:
                    status = json.load(r)["result"]["status"]
                v = status.pop("save_variables", {}).get("variables", {})
                status["saved"] = {
                    k: v.get(k) for k in ("slot_sync", "last_load_slot",
                        "enable_box", "box_count", "retry_step", "load_retry_num")
                }
                print(json.dumps({"time": time.strftime("%H:%M:%S"),
                                  "status": status}, separators=(",", ":")), flush=True)
            except Exception as exc:
                print(json.dumps({"time": time.strftime("%H:%M:%S"),
                                  "error": str(exc)}), flush=True)
            time.sleep(2)
    except KeyboardInterrupt:
        pass

if __name__ == "__main__":
    main()
