# QIDI Q2 host interfaces, object dependencies and state

**Documentation only.** Scope: modified 01.01.03.04 Q2 with one V1 Box; see the [baseline](../baseline.md). Source: private interface inventory, object-reference analysis and later offline construction/introspection of native modules (25 December 2026). An inspected symbol, named object or handler is not automatically a registered or reachable interface. No direct operational command or recovery sequence is proposed.

## Interface layers

| Layer | Interface | Role |
|---|---|---|
| External clients | Moonraker and Klipper webhooks | Requests and status subscriptions for Fluidd and other clients |
| QIDI integration | D-Bus service and vendor UI | Additional vendor-specific communication; contract not fully established |
| G-code | Dispatcher, macros and native handlers | Coordinates print, material and device actions |
| Klipper objects | Named dependencies through the object registry | Connects controller, toolhead, sensors, material adapters and persistent state |
| Events | Klipper lifecycle, print-state and homing notifications | Initialization, state transitions and status updates |
| MCU communication | Standard and vendor-specific message families | Timed I/O, sensors and peripherals |
| Alternate Box transport | RS-485 device/protocol objects | Device addressing and remote state; not the active V1 path |

The private archive contains 1,055 callable/interface inventory rows across 22 Cython modules, 431 G-code inventory rows (including upstream entries, repeated names and handler-only candidates), 20 changed-module event-handler rows and 71 persistent-variable inventory rows. These totals count inventory entries, not distinct callable APIs or fully verified behaviors.

## Host object references

The following table selects object names reported by the lookup-reference inventory and corroborated where available by the architecture and native interface reports. A dependency can be conditional or refer to an alternative adapter; the direction means that the module refers to the object, not that every execution invokes it.

| Module | Selected referenced objects | Role |
|---|---|---|
| `multi_color_controller` | `box_extras`, `box2base`, `box485`, `box_stepper`, `gcode`, `gcode_move`, `toolhead`, `webhooks`, `save_variables` | Task dispatch and adapter selection |
| `box_extras` | `box_stepper`, `box_rfid`, `extruder`, `pins`, `multi_color_controller`, `print_stats_manager`, `save_variables`, `pause_resume` | V1 feed logic and shared state |
| `box_stepper` | `box_rfid`, filament switch, `stepper_enable`, `toolhead`, `print_stats`, `multi_color_controller` | Per-slot transport and sequence integration |
| `box2base` | `box485`, `extruder`, `toolhead`, `multi_color_controller`, `save_variables`, `pause_resume` | V2 orchestration |
| `box_device` | `box2base`, `box485`, filament switch, `print_stats`, `save_variables`, `toolhead` | Remote Box device state |
| `box485_multicolor` | `box2base`, `box485_mutex`, `mcu`, `toolhead`, `print_stats` | RS-485 transport and bus/device management |
| `box_detect` | `box_extras`, `idle_timeout`, `toolhead`, `gcode` | Box discovery and integration |
| `box_autofeed` | `box_stepper`, `pins`, `pause_resume`, `print_stats` | Alternate/older feed logic; not mapped on the audited process |
| `toolhead.py` | `box2base`, `box485`, `gcode`, `pins` | Vendor integration of motion and remote material devices |

Object names are not import paths: the configured object `box485` belongs to the RS-485 subsystem and is not evidence that a standalone `box485.so` exists in the audited inventory.

## External material operation interfaces

The [F17 integration](../../patches/fluidd/README.md) already documents native Load/Unload operations and their observed states. The controller's offline introspection reported registered handler names for Load, Unload, retry/stop, RFID, material metadata, tool changes and print-start integration. Examples of the documented native entry-point names are `LOAD_FILAMENT_CONTROL`, `UNLOAD_FILAMENT_CONTROL` and `UPDATE_FILAMENT_INFORMATION`. The archive additionally reports controller webhooks for material information and flow stop. These names are identification aids, not instructions to invoke operations or substitute direct low-level control. A handler name alone does not establish a callable interface on another build.

The vendor controller owns the sequence. `BOX_HEAT`, `BOX_LOAD`, `BOX_CUT`, `BOX_UNLOAD` and `BOX_WIPE` are observed task labels, not interchangeable G-code commands. See [observable operation flows](../qidibox/operation-flows.md).

## State is distributed

```mermaid
flowchart LR
    UI[Client / status display] --> CMD[Controller request]
    CMD --> Q[Task queue]
    Q --> A[Selected material adapter]
    A --> S[Live adapter and slot state]
    S --> STAT[Status snapshot]
    S --> P[Persistent variables]
    PHY[Physical filament sensors] --> A
    P -. Restored context .-> A
    STAT --> UI
```

The diagram is a functional state model, not an exhaustive call graph.

| State category | Observed identifiers | Interpretation |
|---|---|---|
| Operation | `flow_id`, `current_queue`, `current_step`, `is_paused` | Current or recently reported task state; a partial update is not a completion signal. |
| Logical loaded slot | `loaded_slot`, `last_load_slot` | Reported material association; can disagree with actual physical position following an interruption. |
| Synchronization | `slot_sync` | Association with a slot motor, not measured physical feed. |
| Retry | `retry_step`, `load_retry_num` | Retained context/counter; not permission to repeat a physical operation. |
| Per-slot status | `slotN`, insertion/runout fields | Adapter-dependent state, not a universal enum. |
| Material information | `last_load_filament_id`, current material identifiers | Cross-reference to the host material catalog. |
| Physical sensing | Hub, extruder, slot and buffer signals | Interpret using the active adapter and sampling context. V1 Hall/photo compatibility fields do not measure V1 buffer movement. |

State also resides in ordinary print statistics, toolhead/extruder objects, macros and hardware inputs. It cannot safely be recovered by treating a saved variable as the sole source of truth. The published F22 reset attempt is explicitly withdrawn. See [F22](../22-box-unload-recovery.md) and [F19](../19-box-sync.md).

The report identifies a status-diff issue (RE-030) in which transitions to null may be omitted from subscriptions. It was reproduced offline; a live F17 incident has not been attributed to it. Clients must distinguish complete snapshots from incremental updates.

## Lifecycle and hardware contracts

Native introspection reported registrations for lifecycle events such as `klippy:ready` and `klippy:connect`. Examples of the reported module/event association are the controller and V1/V2 initialization at readiness, probe integration with homing lifecycle, and RS-485 device management consuming print-state changes. These registrations are not a guarantee of correct ordering or completeness. The archive's synthetic construction captured only the events reachable under the supplied test options.

The vendor MCU message families form another interface boundary. The original host expects custom sensor, RFID, motor and other peripheral commands. See [host/MCU architecture](system-architecture.md). A symbol or command family name does not specify timing, fault semantics, safe limits or compatibility with upstream.

The private report's complete signatures, binary excerpts, command payloads, private logs and reconstructed implementation are deliberately not published. No firmware or configuration change is included.
