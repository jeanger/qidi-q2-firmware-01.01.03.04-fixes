# F22 — QIDI Box: stale loaded slot after failed unload

**Classification:** reproduced persistent state inconsistency; manual recovery workaround. No firmware patch or unattended reset. Initial cause of the unload failure unknown.

## Scope and evidence (24 December 2026)

One modified QIDI Q2 with one QIDI Box, SoC package 01.01.03.04 (NA baseline; see [baseline](baseline.md)). The F12 saved-variables patch was installed. A relationship to F12, the other modifications, or the preceding speed test has not been established. Stock-only reproduction and other firmware/Box variants have not been tested.

At the end of a PLA speed test, the printer reported:

```text
Code:QDE_004_009; Message:Extruder unloading failure.
Extruder unload again: EXTRUDER_UNLOAD SLOT=slot1
Step BOX_UNLOAD failed. Pausing flow.
```

The first two lines occurred at print end; the third occurred during subsequent failed loading attempts. The operator reported the affected slot and PTFE path empty with a red slot LED. The Box was online. Reload attempts and restarts failed to clear the loaded-slot indication. The first restart included a host reboot, as shown by the short Linux uptime. A requested flow stop did not resolve the subsequent recurrence.

The error-time log reported `b_endstop_state = 1` and `e_endstop_state = 0`; a later API snapshot reported `b_endstop_state = 0`. These are different sampling times, not proof of a stuck or defective sensor. The initial trigger could still be mechanical or sensor-related.

Sanitized selected values (not complete logs):

| Field | Failed flow | After host restart, before loading | After targeted reset and Klipper restart |
|---|---|---|---|
| controller task | BOX_UNLOAD, paused | idle | idle |
| controller box.loaded_slot | slot1 | slot1 | empty string |
| controller extruder_limit_state | false | false | false |
| saved last_load_slot | slot1 | slot1 | empty string |
| saved retry_step | EXTRUDER_UNLOAD2_1 | EXTRUDER_UNLOAD2_1 | empty string |
| saved slot_sync | slot-1 | slot-1 | slot-1 |
| saved slot1 | -2 | 0 | 0 |

In the failed-flow snapshot, the affected Box insertion fields were both 0 and the general filament sensor reported false (disabled). A disabled sensor is not independent proof of an empty path. The semantics of slot value -2 were not established.

The installed Python saved-variables module defines empty-string defaults for last_load_slot and retry_step. The Box control logic resides in compiled Cython modules, so its exact recovery transitions have not been inspected at source level. Resetting both values and restarting Klipper cleared the stale loaded slot on this device. We cannot isolate which reset was necessary. Full supervised load/unload and subsequent print validation remain pending.

Related report: [QIDITECH/QIDI_Q2 #46](https://github.com/QIDITECH/QIDI_Q2/issues/46) describes a similar end-of-print empty-slot/unload symptom; its particular spool-runout trigger was not established locally. Keep this finding separate from [F19 silent extrusion loss](19-box-sync.md).

## Read-only diagnosis

Use the following on the printer via authorized SSH. It queries only local Moonraker and prints selected status fields, not complete responses or hardware identifiers.

```sh
curl -fsS 'http://127.0.0.1:7125/printer/objects/query?multi_color_controller&save_variables' |
python3 -c '
import json, sys
s = json.load(sys.stdin)["result"]["status"]
m = s["multi_color_controller"]
v = s["save_variables"]["variables"]
print("Task:", m["task"])
print("Operation:", m["operation"])
print("Loaded slot:", repr(m["box"]["loaded_slot"]))
print("Extruder sensor:", m["extruder_limit_state"])
for k in ("last_load_slot", "slot_sync", "retry_step", "slot1"):
    print(k, "=", repr(v.get(k)))
'
```

This example shows the observed slot1 case (zero-based slot naming). Do not apply it blindly to other slots or configurations. Review the matching installed defaults and sensor/insertion state independently. If status cannot be obtained, the filament path cannot be verified empty, or readings are contradictory, stop and investigate the physical path or contact support.

## Manual recovery (only for the matching stale state)

1. Follow [AGENTS.md](../AGENTS.md): verify exact running firmware and configuration. Use the reviewed [cold/idle preflight](../tools/check_idle.py) on the printer; require readiness, zero heater targets, no active/paused print, no movement, and all reported heaters at or below 45 C. Maintain exclusive physical control and prevent queued jobs or remote commands. The preflight is only a snapshot.
2. Physically verify that there is no filament loaded anywhere from the Box through the shared hub, buffer, PTFE path and extruder. Do not rely on a software flag, or pull cold filament from the hotend. If uncertain, stop rather than clear the recorded state. The Box must be online and task/operation idle. An active/paused flow must be resolved through normal controls first; if it cannot be stopped safely, seek support.
3. Match the post-restart stale state above: slot1 recorded loaded, last_load_slot slot1, retry_step EXTRUDER_UNLOAD2_1, extruder limit false, slot1 0. Verify the affected insertion sensors also indicate empty. Do not clear any other state or change material profiles.
4. Back up the actual saved-variables file (verify its configured path first). For the audited layout, an authorized SSH session can run the following with an approved sudo operation. The timestamped backup is private; verify the copy and transfer it off-device to protected storage before continuing.

```sh
F=/home/qidi/printer_data/config/saved_variables.cfg
B="$F.before-f22-$(date +%Y%m%d-%H%M%S)"
sudo test -f "$F" && sudo test ! -e "$B" &&
sudo cp -a -- "$F" "$B" &&
sudo cmp -- "$F" "$B"
```

5. With separate operator approval, recheck cold/idle and exclusive access. Enter each line individually in the local Fluidd console, waiting for success before the next. These use the existing SAVE_VARIABLE command, not direct edits to the configuration file.

```gcode
SAVE_VARIABLE VARIABLE=retry_step VALUE='""'
SAVE_VARIABLE VARIABLE=last_load_slot VALUE='""'
```

If either command fails, stop and inspect the state; do not restart into an uncertain partial update. Query the values before restarting. The controller's cached loaded_slot may not change until restart.

6. After another readiness check and approval, issue `RESTART` in the console. Wait until ready, then re-run the read-only query. Success at this stage means both variables and loaded_slot are empty strings, task and operation idle, and the physical empty path still agrees with sensor state. The observed slot_sync and slot1 values were not edited.
7. Only then, with separate approval and supervision, perform a normal material load and unload using the vendor controls. Confirm the physical path, correct material/profile, and return to idle. Stop on any renewed error; do not repeat resets to mask a jam.

## Recovery limits and rollback

This is a manual correction of inconsistent persistent state, not a repair of the unloading algorithm. Do not run these commands at boot, in PRINT_END or as a generic reset macro. A real loaded filament may be present even if an exposed sensor is false. Do not alter thermal protection, switches, motors, firmware, or slot_sync.

If verification fails, stop and diagnose read-only. Retain the private backup and original observed values. Restoring those two original values would deliberately restore the inconsistent state; it is not a normal operational recovery. If file restoration is necessary, follow the repository's cold/idle, approval, exclusive access and off-device backup gates; preserve ownership and mode, stop Klipper before restoring the verified backup to the exact original path, and recheck all settings and readiness after restart. Do not overwrite subsequently changed settings without review. If the physical state remains uncertain, leave the printer out of service and contact QIDI.

Validation: before/after API state and successful restart observed on one modified device. No source-level causal proof, stock comparison, live post-recovery load/unload or print regression yet. No raw device log, private backup, source file or identifying data is published.
