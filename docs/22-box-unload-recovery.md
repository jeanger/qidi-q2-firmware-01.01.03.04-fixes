# F22 — QIDI Box: stale loaded slot after failed unload

**Classification:** reproduced persistent state inconsistency; secondary empty-slot validation defect confirmed by static binary inspection; recovery attempt FAILED. No validated workaround or firmware patch. The corrected report fits an inlet transition during unloading; physical cause of the unload failure remains unknown.

See the [QIDI Box research notes](qidibox/README.md) and [F22 state-machine analysis](qidibox/f22-unload-state-machine.md) for the later binary findings. The [hub-sensor diagnostic follow-up](qidibox/f22-hub-sensor-diagnostics.md) separates the physical observations, sensor-state polarity and open hardware/host hypotheses.

> **Do not apply the earlier two-variable reset.** It cleared the reported loaded slot, but the next normal Load command caused a Klipper shutdown. The procedure has been withdrawn; the observed empty-string defaults are not established as valid operational values.

## Scope and evidence (24 December 2026)

One modified QIDI Q2 with one QIDI Box, SoC package 01.01.03.04 (NA baseline; see [baseline](baseline.md)). The F12 saved-variables patch was installed. A relationship to F12, the other modifications, or the preceding speed test has not been established. Stock-only reproduction and other firmware/Box variants have not been tested.

At the end of a PLA speed test, the printer reported:

```text
Code:QDE_004_009; Message:Extruder unloading failure.
Extruder unload again: EXTRUDER_UNLOAD SLOT=slot1
Step BOX_UNLOAD failed. Pausing flow.
```

The first two lines occurred at print end; the third occurred during subsequent failed loading attempts. The operator reported the affected slot and PTFE path empty with a red slot LED. The Box was online. Reload attempts and restarts failed to clear the loaded-slot indication. The first restart included a host reboot, as shown by the short Linux uptime. A requested flow stop did not resolve the subsequent recurrence.

The error-time log reported `b_endstop_state = 1` and `e_endstop_state = 0`; a later API snapshot reported `b_endstop_state = 0`. The later offline tests report that the V1 error log inverts the hub sensor value relative to the API; both samples indicated filament detected. They are not proof of a stuck or defective sensor.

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

In the failed-flow snapshot, the affected Box insertion fields were both 0 and the general filament sensor reported false (disabled). A disabled sensor is not independent proof of an empty path. The later offline tests identify slot value -2 as failed extruder unload in the examined V1 path.

The installed Python saved-variables module defines empty-string defaults for last_load_slot and retry_step. The Box control logic resides in compiled Cython modules. Subsequent offline binary inspection established the specific invalid-lookup path below, but not the complete recovery transitions. Resetting both values and restarting Klipper cleared the stale loaded slot on this device. We cannot isolate which reset was necessary. The next normal Load command failed and caused a Klipper shutdown. The reset is therefore not a usable recovery workaround.

Related report: [QIDITECH/QIDI_Q2 #46](https://github.com/QIDITECH/QIDI_Q2/issues/46) describes a similar end-of-print empty-slot/unload symptom; the corrected third-pass analysis places the affected inlet transition during unloading, not a spool end during printing. The similar symptom is not evidence of an identical trigger; physical cause remains unknown. Keep this finding separate from [F19 silent extrusion loss](19-box-sync.md).

## Follow-up — 25 December 2026

The saved runout counter and historical failure record align with the original modules' behavior in offline emulation. The report associates `load_retry_num = 3000` with three failed attempts. It also shows that a normal load with a hub reporting empty can overwrite a stale slot marker; this is not a validated hardware recovery. A filament remnant or a sticking sensor remains possible. See the [updated research summary](reverse-engineering/research-update-2026-12-25.md). The earlier manual reset is still withdrawn.

The separate [USB Box MCU study](mcu/usb-box.md) supports the host ownership of the persisted loaded-slot state. It uses public Plus4 source as additional comparison evidence, not proof of identical Q2 behavior. The saved runout counter does not establish a spool end during printing. Rechecked original-module tests fit the inlet becoming empty during retraction while the hub still reports filament; the exact end-of-print command is unknown. The earlier spool-end inference is withdrawn. See [hub-sensor diagnostics](qidibox/f22-hub-sensor-diagnostics.md) for the comparison and remaining hypotheses. The physical cause and safe recovery remain open.

## Fourth-pass update — input-level evidence and extension feasibility

The new [hub-sensor follow-up](qidibox/f22-hub-sensor-diagnostics.md) reports that all five selected post-incident MCU startup records indicate a low hub input, including reported cold starts, compared with 30 of 31 earlier records showing high. This supports a persistent input-path problem rather than solely retained software state. The exact physical fault and actual recovery remain unknown. The fourth pass also reports successful offline validation of a draft that rejects the secondary invalid-state operation without changing saved values. This is not a released patch or a validated repair. See [extension research](reverse-engineering/phase4-patchability.md). The earlier manual reset remains withdrawn.

## Persistence follow-up — 25 December 2026

[Additional persistence research](qidibox/persistence-and-concurrency.md) confirms that native Box variable writers bypass the installed F12 atomic update route. Incomplete-file acceptance and a lost-update model were tested offline. Neither establishes that the historical F22 file was truncated or that mixed writers caused the incident; the persistent MCU input indication remains a separate observation. No new state reset or recovery procedure is proposed.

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

## Failed recovery attempt — follow-up on 24 December 2026

Two persistent fields were set to empty strings and Klipper was restarted. Although the API then showed an empty loaded_slot, the next operator-initiated LOAD_FILAMENT_CONTROL command failed. Sanitized traceback excerpt:

```text
MultiColorController.cmd_LOAD_FILAMENT_CONTROL (line 1670)
TaskQueueManager.start_flow (line 462)
FlowTask.run (line 343)
BoxAdapterV1.unload_filament (line 1092)
configparser.Error: Unknown config object 'box_stepper '
Transition to shutdown state: Internal error on command:"LOAD_FILAMENT_CONTROL"
```

The attempted lookup lacks a slot name. Subsequent static inspection of `multi_color_controller.so` confirms that `BoxAdapterV1.unload_filament` checks its target unload slot against `None`, but does not reject the empty string before concatenating `box_stepper ` and invoking the object lookup. This explains the secondary failure; see the [detailed analysis](qidibox/f22-unload-state-machine.md). It does not explain the initial QDE_004_009. This establishes that the earlier reset did not restore loading and can lead to a shutdown on this configuration. Do not reproduce it deliberately.

## Historical state evidence and next investigation

Two historical status snapshots from 23 December (same device, standby) contain last_load_slot = 'slot16', loaded_slot = 'slot16', retry_step = None, slot_sync = 'slot-1', and extruder_limit_state = false. These are historical observed values, not a recommendation to write them or a proof that slot16 always means no filament. Static inspection confirms a special `slot16` branch and a conditional early return based on `b_endstop_state`. Neither establishes that writing the historical values would be safe. The full semantics and compatibility with the actual physical path must be established. No further state modification has been validated.

Keep the printer out of service while the state or physical path is uncertain. Retain private backups. Follow [AGENTS.md](../AGENTS.md) for read-only inspection, physical path checks, cold/idle readiness and separately approved recovery; seek vendor support if the state cannot be recovered safely. Do not use a factory reset, blind state edits, or a startup reset macro as a substitute for diagnosis. Do not disable sensors or safety protections.

Validation: stale state reproduced; proposed two-field reset cleared reported state but failed functional validation with Klipper shutdown. Secondary missing empty-string validation confirmed offline. Stock reproduction, root cause of initial unload failure, and safe recovery remain open. No raw device log, private backup, source file or identifying data is published.
