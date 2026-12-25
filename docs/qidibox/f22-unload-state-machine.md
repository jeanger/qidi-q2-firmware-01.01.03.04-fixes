# F22 — QIDI Box unload state machine and invalid stepper lookup

**Status:** persistent state inconsistency reproduced; a secondary input-validation defect confirmed by static binary inspection. No validated repair. The corrected third-pass report fits an inlet transition during unloading, not a spool end during printing; the physical cause of QDE_004_009 remains unknown.

## Scope and method

24 December 2026, one modified QIDI Q2 with one QIDI Box, SoC package 01.01.03.04. See [F22 incident history](../22-box-unload-recovery.md) for the operator's observations, the unsuccessful reset and the baseline limitations.

The installed Box-related shared objects were examined offline on copies. The inspected relevant files are AArch64 ELF shared objects with Cython-generated symbols and DWARF information. Static inspection used symbol tables, disassembly, debug line information and decoded Cython string constants. The vendor modules were not imported, executed, patched or redistributed. The descriptions below are reconstructions of specific observed branches, not original Python source or a complete decompilation.

## Observed failure chain

1. At print end, QDE_004_009 reported extruder unloading failure. The affected slot and PTFE path were reported empty, but the controller still indicated a loaded slot and the slot LED was red.
2. Reloading and restarting did not clear the state. Saved variables continued to identify slot1 and an unload retry.
3. An experimental two-field reset to empty strings followed by a Klipper restart cleared the reported loaded slot. It did not restore functionality: the next normal Load command caused a Klipper shutdown. That reset was withdrawn; do not repeat it.

Selected, sanitized observations from the same device:

| Field | Earlier standby (23 Dec) | Failed flow (24 Dec) | After failed recovery attempt, before next Load |
|---|---|---|---|
| `last_load_slot` | `'slot16'` | `'slot1'` | `''` |
| `loaded_slot` | `'slot16'` | `'slot1'` | `''` |
| `retry_step` | `None` | `'EXTRUDER_UNLOAD2_1'` | `''` |
| `slot_sync` | `'slot-1'` | `'slot-1'` | `'slot-1'` |
| `extruder_limit_state` | false | false | false |

The earlier standby snapshots also reported `b_endstop_state = 1`. The original error-time log reported B = 1, E = 0; a later failed-flow API snapshot reported B = 0 and the affected insertion field = 0. Later offline tests report that the V1 error log inverts the API hub value. Both samples indicated filament detected; neither proves a defective sensor. The final post-reset B state was not established. The general filament sensor had been disabled in the failed-flow capture, so that reading alone cannot certify an empty path.

## Confirmed secondary defect: empty stepper suffix

Observed traceback after the **failed recovery attempt** (not the initial unload failure):

```text
BoxAdapterV1.unload_filament (line 1092)
configparser.Error: Unknown config object 'box_stepper '
Internal error on command:"LOAD_FILAMENT_CONTROL"
```

The relevant module is `multi_color_controller.so`, function `BoxAdapterV1.unload_filament`. Static analysis confirms the following control-flow details:

- The function examines `box1base.b_endstop_state`. A truthy value leads to an early successful return from the unload function.
- Otherwise it compares a value obtained from the persistent variables with the special value `slot16`. That branch reports inability to identify the loaded filament and returns failure rather than looking up a Box stepper. It is not proof that slot16 always denotes an empty path.
- In the normal Box unload branch, the function obtains `task_queue_manager.target_unload_slot` and tests whether it is Python `None`. It does not reject the empty string at that check.
- It concatenates the literal prefix `box_stepper ` with the target slot and calls the printer's object lookup. For an empty string this produces the invalid object name seen in the traceback.

For reproducibility, the inspected binary contains the None comparison at virtual address 0x7138c (conditional branch at 0x71390), string concatenation at 0x713d8 and lookup call at 0x71408. These addresses are specific to the inspected build, not general patch offsets. The traceback identifies the generated source mapping as line 1092.

Minimal illustrative model of the observed defect (not vendor source; not a proposed patch):

```python
target = ""
assert target is not None
assert "box_stepper " + target == "box_stepper "
```

The evidence establishes missing empty-string validation in this unload path and explains the secondary shutdown. It does not establish that the original unload failure was caused by the same defect. A valid slot name must be determined from the actual configured objects and consistent controller/physical state; merely rejecting an empty string would not recover the original incident.

## Follow-up: why the stale marker may persist

The later private static analysis (RE-002) reports that successful V1 stepper unload paths clear the saved loaded-slot marker, while failed/empty-hub branches leave it in place. This explains how an inconsistent persisted state could survive a restart and aligns with the observed F22 history. It is a different layer from the adapter-level early return and the empty-string lookup described above; those observations are not contradictory. The new branch analysis has not been independently repeated against the original binary in full.

RE-003 is withdrawn: the original interpretation of the log polarity was incorrect. Later offline execution also shows a normal load can overwrite the stale marker when the hub reports empty (RE-002); it is not an unconditional deadlock. The physical cause of the unload failure and a safe recovery procedure remain unverified. See the [25 December update](../reverse-engineering/research-update-2026-12-25.md). See the [research register](../reverse-engineering/findings.md).

The [hub-sensor diagnostic follow-up](f22-hub-sensor-diagnostics.md) records the operator's physical observations and the open manufacturer-assisted diagnostic questions. The fourth-pass [state model](v1-state-model.md) adds historical MCU startup input evidence (not a new physical measurement). An offline draft reportedly prevents the secondary invalid-slot shutdown without changing saved values; no patch or hardware repair has been validated.

## Persistence and task-state follow-up

The [25 December persistence research](persistence-and-concurrency.md) establishes independent native write paths outside F12 and records the isolated reader and mixed-writer model tests. Static notes identify possible task-cleanup gaps and additional sources of target-slot state. Reachability and consequences remain subject to offline lifecycle tests. The secondary invalid-slot shutdown was previously reproduced in a full original-host simulation. No relationship to the initial sensor fault or recovery fix is established.

## Open questions

- Why did the original unload fail? Mechanical obstruction, filament transport, sensor state and state-transition logic are still candidates.
- What are the full semantics and valid transitions for `slot16`, `retry_step` and `slot_sync`? Historical values are evidence, not reset instructions.
- Does the hub still report filament when the physical path is confirmed empty? Other exposed fields still need mapping to the actual hardware.
- Can the state be recovered via a supported sequence without bypassing safeguards? Does the same issue occur on unmodified firmware? Interaction with F12 and other local changes remains untested.

## Read-only next diagnostic

Run on the printer through authorized SSH, while it is not printing. No root privileges are required for a working local Moonraker query. Only selected status fields are printed; the command does not move hardware, heat, modify configuration or reset the controller.

```sh
curl -fsS 'http://127.0.0.1:7125/printer/objects/query?multi_color_controller&save_variables&webhooks&extruder&print_stats' |
python3 -c '
import json, sys
s = json.load(sys.stdin)["result"]["status"]
m = s["multi_color_controller"]
b = m["box"]
v = s["save_variables"]["variables"]
print("Klipper:", s["webhooks"]["state"])
print("Print:", s["print_stats"]["state"])
print("Nozzle:", s["extruder"]["temperature"])
for k in ("loaded_slot", "last_load_slot", "b_endstop_state",
          "e_endstop_state", "box0_filament_inserted_1"):
    print(k, "=", repr(b.get(k, "<missing>")))
print("Extruder sensor:", m["extruder_limit_state"])
for k in ("last_load_slot", "slot_sync", "retry_step", "slot1"):
    print(k, "=", repr(v.get(k, "<missing>")))
'
```

The slot-specific fields refer to the observed slot1 case. A missing field is not a sensor reading. Verify the actual physical path, controller readiness and cold idle state before considering any individually approved recovery operation. If status or physical state is inconsistent, stop and seek supported recovery. Do not disable endstops, force a load/unload, or use these historical values as a recipe for writing persistent state.

Further validation: none on hardware since the failed recovery attempt. No firmware patch or runnable recovery helper accompanies this finding. The separate [F19](../19-box-sync.md) extrusion-loss investigation is still open.
