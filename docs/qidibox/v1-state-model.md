# V1 USB Box — state model and diagnostic semantics

25 December 2026, fourth private research pass. Scope: one modified Q2, SoC 01.01.03.04 (NA), V1 USB Box 02.03.01.13. The model summarizes original-module offline analysis and reported historical observations. It is not a recovery procedure, complete formal specification or validated hardware test.

## Physical input, interpreted state, persistence

```mermaid
flowchart TD
    S[Physical switch / input] --> M[USB Box MCU]
    M --> R[Reported initial input level]
    M --> H[Host interpreted input state]
    R --> L[Klipper startup log]
    H --> A[Moonraker status]
    H --> C[Material-operation controller]
    C <--> V[Persistent slot and retry markers]
    C --> O[Commanded Box operations]
```

The V1 MCU does not maintain the host's material-slot database. A saved slot marker is not a live sensor reading. The report also identifies host-mediated stop signal handling; the complete physical timing and fault behavior are not established. Do not manipulate signals or bypass endstops. See [USB Box MCU research](../mcu/usb-box.md).

The new study reports a distinction between the MCU's startup input report and host status initialization. Initial host status alone cannot reliably distinguish a currently detected filament from an input that has not yet been evaluated. The MCU-generated startup report provides an additional diagnostic observation for the examined configuration.

| Source | Interpretation in this V1 configuration |
|---|---|
| API `box.b_endstop_state` | 0 = filament indicated; 1 = empty indicated |
| Error-time text-log field `b_endstop_state` | Inverted relative to the API |
| MCU startup `buttons_read_state` report for hub | 0 = low/filament indicated; 1 = high/empty indicated |
| V1 compatibility Hall/photo fields | Reported placeholders, not actual buffer measurements |
| `box.loaded_slot` | Logical host marker, not a physical sensor |

Each source has its own meaning; do not compare numerical values blindly between messages or variants.

## Reported logical slot states

| Value | Meaning in the examined host path |
|---|---|
| 0 | Inlet empty |
| 1 | Parked |
| 2 | Loaded to toolhead |
| 3 | Inserted / operation in progress or interrupted |
| -1 | Slot-level operation failed or not loaded |
| -2 | Toolhead-level load/unload failure |

The report identifies `slot16` as the no-Box-slot marker and `slot-1` as the no-synchronization marker in the inspected paths. An empty string is not an equivalent neutral value. `last_load_slot`, `slot_sync`, `retry_step` and slot markers are host-managed state. Their complete semantics on other adapters or versions are not established.

```mermaid
stateDiagram-v2
    [*] --> Parked
    Parked --> Loaded: successful load
    Loaded --> Parked: successful unload
    Loaded --> Failed: unload failed
    Failed --> Failed: occupied hub still indicated
    Failed --> Loaded: successful normal load after clear hub
```

This simplified diagram describes selected reported transitions, not every possible flow. It is not a command sequence or instruction to edit saved variables.

## Experimental offline analysis

[q2-state](../../experimental/q2-state/README.md) applies a conservative subset of this model to full status JSONL captures and existing monitor records. It distinguishes absent data from explicit invalid markers, suppresses cross-view comparison during known or incomplete task transitions, and tracks repeated candidates. It cannot establish physical travel, identify a sensor defect or read the on-disk variables file. It does not issue commands or change state.

## F22 interpretation

The corrected third-pass tests fit the inlet opening during unloading. In the fourth pass, historical initial input levels were distinguished from API values: five starts after the fault reported the hub input low; 30 of 31 earlier starts reported high. This strengthens a persistent sensor/input-path hypothesis and weakens a sole retained-host-state explanation. It does not identify a defective part or prove a specific electrical fault.

For the known one-V1-Box configuration, the report associates the second of six complete `buttons_read_state` entries for the Box MCU during configuration with the hub. This identification depends on the exact configuration and message order; incomplete or differently ordered groups cannot be interpreted as a known hub reading. Review existing logs only and follow [F22 diagnostic guidance](f22-hub-sensor-diagnostics.md). Do not restart, run motor operations or open the hub solely to reproduce a fault.

Offline simulation reported that the normal controller can update a stale marker after the sensor reports clear and a later normal load succeeds. This is not a hardware-validated recovery path. Maintain cold/idle readiness and manufacturer-supported repair. The earlier manual reset is withdrawn.

See [fourth-pass extension research](../reverse-engineering/phase4-patchability.md), [F22 history](../22-box-unload-recovery.md) and [F19](../19-box-sync.md). No private logs, device identifiers, executable changes, proprietary source or safety-sensitive operational sequences are published.
