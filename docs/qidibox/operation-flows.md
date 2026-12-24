# QIDI Box — observable operation flows

Scope: one modified Q2 with a single Box, SoC package 01.01.03.04; observations recorded during the December 2026 audit. This is a functional reference derived from documented native status observations, not reconstructed vendor source, an exhaustive state machine or an implementation specification.

Evidence sources: [F17 native operation observations](../../patches/fluidd/README.md#native-load--unload-and-state-handling), [F19 monitored print](../19-box-sync.md), [F22 incident history](../22-box-unload-recovery.md) and [F22 offline analysis](f22-unload-state-machine.md). The diagrams describe selected observed paths, not all firmware variants. No new hardware test is implied.

## 1. Normal native operations — observed task queues

The firmware owns motion, heating, cutting, feed and purge operations. The dashboard requests a native operation and observes the reported task status. These diagrams group the recorded task queue labels; they do not prescribe how to drive motors or heaters.

### Load (F17)

The touchscreen test with physical slot 4 reported flow ID 1, duration 149 seconds and this task queue:

```mermaid
flowchart TD
    A[Operator requests native Load] --> H[BOX_HEAT]
    H --> L[BOX_LOAD]
    L --> W[BOX_WIPE]
    W --> C[Reported completion]
    C --> I[Idle status]
```

A later successful dashboard load of physical slot 3 was reported after 133 seconds. Those times are observations, not expected deadlines. Intermediate physical actions, sensor thresholds and all error branches are not characterized in these captures.

### Unload (F17)

The touchscreen test with physical slot 4 reported flow ID 3, duration 89 seconds:

```mermaid
flowchart TD
    A[Operator requests native Unload] --> H[BOX_HEAT]
    H --> K[BOX_CUT]
    K --> U[BOX_UNLOAD]
    U --> C[Reported completion]
    C --> I[Idle status]
```

The two loaded-slot fields changed before the observed task had finished. A single intermediate slot value or heater target is not a completion signal. The final physical filament position still needs independent confirmation. Eject behavior and multi-Box behavior are outside the verified scope.

## 2. State interpretation — observation, not a reset recipe

| Layer | Example reported fields | Interpretation limit |
|---|---|---|
| Task progress | flow_id, current_queue, current_step, is_paused | A partial or missing status update cannot establish idle or success. |
| Logical material path | loaded_slot, last_load_slot | Software's reported state; not direct evidence of physical filament position. |
| Synchronization | slot_sync | Reported synchronization association, not measured physical feed. |
| Physical sensing | filament_detected, extruder_limit_state, buffer and insertion signals | Individual sensors see only their own location; semantics and sampling times matter. |
| Persistent recovery | retry_step | Stored retry context, not proof that the same action is still mechanically appropriate. |

The historical special slot values reported in F17 and F22 are not interchangeable reset defaults. Do not write them based on this table.

The following is an original conceptual model of evidence needed to evaluate completion, **not** a description of a specific implementation or safety interlock:

```mermaid
flowchart TD
    A[Native request observed] --> B[Matching task progress observed]
    B --> C{Full status available?}
    C -->|No| U[Outcome uncertain]
    C -->|Yes| D{Task ended without reported error?}
    D -->|No or unclear| U
    D -->|Yes| E{Logical state and physical observation agree?}
    E -->|No or unknown| U
    E -->|Yes| F[Record observed outcome]
```

If the outcome is uncertain, do not automatically retry, bypass a sensor or overwrite stored values. A status snapshot is not a hardware interlock.

## 3. F22 — observed failure and recovery history

The following diagram summarizes the recorded incident and subsequent unsuccessful recovery attempt. It is not a general error-handling algorithm.

```mermaid
flowchart TD
    A[Print ended] --> B[Native unload reported QDE_004_009]
    B --> C[Reported loaded slot persisted]
    C --> D[Restart did not clear the inconsistency]
    D --> E[Experimental state reset - withdrawn]
    E --> F[Subsequent native Load request]
    F --> G[Invalid stepper object lookup and Klipper shutdown]
```

A failed load request exposed an additional observed queue containing BOX_HEAT, BOX_UNLOAD, BOX_LOAD and BOX_WIPE; the flow paused at BOX_UNLOAD. That is evidence of a particular recovery path, not an instruction to invoke those stages individually.

The original unload failure and the later lookup exception have not been established as the same underlying defect. The [F22 binary analysis](f22-unload-state-machine.md) confirms the secondary validation issue only. No validated repair exists. The reset shown above must not be repeated.

## 4. F19 — feed and buffer model

The separate [buffer control note](buffer-control.md) contains a functional observation diagram and questions awaiting independent verification. The Box and extruder can be reported enabled simultaneously during normal printing; the monitor does not measure actual filament transport.

## 5. Remaining unknowns

- How all native task variants are chosen and how they transition after timeouts, interruptions and sensor faults.
- Exact physical meanings of the B/E endstop signals across connected hardware variants.
- How synchronization loss, sensor events and the native retry mechanism interact.
- Which interfaces differ across the Box hardware generations.
- Whether the documented F19 and F22 failures occur on otherwise stock firmware.

The published material is limited to original descriptions and diagrams of observable behavior, already documented technical findings and clearly identified research models. No vendor implementation, reconstructed source, callable recovery helper or direct control sequence is distributed. Follow [AGENTS.md](../../AGENTS.md) for all device work.
