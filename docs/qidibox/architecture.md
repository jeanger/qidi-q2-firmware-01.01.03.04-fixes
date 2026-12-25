# QIDI Box architecture — controller, adapters and module dependencies

Scope: SoC package 01.01.03.04 on the audited modified Q2 with one **V1 Box**, as identified by its configuration and historical record. The original native modules were separately investigated offline; the public diagrams are original functional descriptions of the reported structure, not recovered source code or exhaustive call graphs. See [research methodology](../reverse-engineering/methodology.md).

## Adapter selection and material path

```mermaid
flowchart TD
    GC[G-code / native operation request] --> MC[multi_color_controller.so]
    MC --> AD{Material adapter selection}
    AD --> EX[ExternalAdapter]
    AD -->|V1 configuration| V1[BoxAdapterV1]
    AD -->|Alternative V2 path| V2[BoxAdapterV2]
    V1 --> BE[box_extras.so]
    BE --> BS[box_stepper.so]
    BE --> RF[box_rfid.so]
    BS --> BM[V1 Klipper Box MCU]
    RF --> BM
    V2 --> B2[box2base.so]
    B2 --> BD[box_device.so]
    BD --> MB[box485_multicolor.so]
    MB --> BP[box_protocol.so]
    MB --> BB[box485_buffer.so]
    MB --> BR[box485_rack.so]
    MB --> RS[RS-485 peripherals]
```

The report identifies the adapter-selection path during controller readiness: the presence of the configured V1 `box_extras` object selects BoxAdapterV1 rather than the alternative BoxAdapterV2. The external-spool adapter is a separate material path. A loaded shared object, including one for V2, does not prove that the corresponding adapter is in use.

| Module | Reported responsibility | Evidence / active path |
|---|---|---|
| `multi_color_controller.so` | Native operation queue, adapter selection, tool-change and material state coordination | Selected constructor, orchestration, load/unload and status paths exercised offline; present on audited device. |
| `box_extras.so` | V1 Box core: slot coordination, feed correction, buffer/print state integration and RFID orchestration | Selected original functions exercised offline; active V1 object. |
| `box_stepper.so` | Per-slot movement, load/unload state and extrusion synchronization | Selected original functions exercised offline; V1 path. |
| `box_rfid.so` | RFID material-reader interface and tag interpretation | Differential tests against reconstruction; V1 role. |
| `box_detect.so` | Box discovery and host integration | Partial control-flow analysis; not a complete discovery/recovery test. |
| `box_autofeed.so` | Alternate/older automatic-feed logic | Mapped usage not observed; selected functions studied offline. |
| `box2base.so` | V2 Box-level sequence orchestration, material state and device coordination | Partial control-flow analysis; not active V1 adapter. |
| `box_device.so` | Remote V2 Box object and its motor, material and peripheral status | Partial control-flow analysis; no complete remote device validation. |
| `box485_multicolor.so` | RS-485 transport, addressing and managed peripherals | Partial control-flow analysis; full bus interactions not simulated. |
| `box_protocol.so` | RS-485 message encoding/decoding | Reconstruction differentially tested offline; not a public protocol specification. |
| `box485_buffer.so` | RS-485 buffer device status | Differential tests in synthetic model; V2. |
| `box485_rack.so` | RS-485 material rack device abstraction | Differential tests in synthetic model; V2. |

All twelve Box native extensions are included. A separate `box485` object referenced in the report is part of the RS-485 subsystem; the module inventory does not contain a standalone `box485.so`.

The separate [MCU research](../mcu/README.md) adds evidence below this adapter map: the examined [V1 USB Box MCU](../mcu/usb-box.md) does not maintain logical slot/retry state and reports physical inputs to the host; the alternative [RS485 Box](../mcu/rs485-box.md) implements material-operation phases on the device and communicates with a [separate Buffer](../mcu/buffer.md). The latter two images are not the active V1 configuration. No hardware validation was performed.

## V1 coordination and state feedback

```mermaid
flowchart LR
    MC[multi_color_controller] --> BE[box_extras]
    BE --> BS[box_stepper]
    BS --> T[Toolhead / extruder integration]
    PHY[Slot / hub / buffer input] --> BE
    PHY --> BS
    BE -. Status / callbacks .-> MC
    BS -. Status / callbacks .-> MC
    MC --> SV[save_variables]
    BE --> SV
    BS -. Persistent state through host .-> SV
    MC --> WEB[Klipper status / Moonraker]
    RF[box_rfid] -. Material information .-> BE
```

The controller manages higher-level operation flows; `box_extras` and `box_stepper` implement selected V1 behaviors. Their named dependencies include print statistics, toolhead and extrusion integration, the filament switch, pause/resume and the persistent-state service. The shared state is not a single controller variable: the UI's logical view, pending tasks, saved variables and physical sensing can diverge after an interruption.

The report confirms that V1 exposes compatibility Hall/photo fields that are not actual sensor measurements on this path. This is why the earlier F19 trace cannot establish physical buffer motion from those values. See [buffer-control research](buffer-control.md) and the [later research update](../reverse-engineering/research-update-2026-12-25.md).

## Observed operation boundaries

For Load and Unload, the operator/UI sends a native controller request. The controller owns the task queue and the V1 path coordinates slot feed and normal printer operations. The exact heating, cutter, homing and recovery sequence is not an interface for third-party direct control. [Operation flows](operation-flows.md) records normal native task labels observed on the audited printer; [F22](f22-unload-state-machine.md) documents a specific failure path, not a recovery recipe.

The private reference inventory also identifies object lookup dependencies in both directions between material controller, adapter and print/controller state. See [host interfaces](../reverse-engineering/interfaces.md) for a selected dependency table and [system architecture](../reverse-engineering/system-architecture.md) for the SoC/MCU boundaries. An arrow in these diagrams does not establish that a specific call is unconditional or synchronous.

## Verification and further work

Four reconstructed modules (`box_protocol`, `box_rfid`, `box485_buffer`, `box485_rack`) were compared against original modules in the reported offline sandbox. The other eight reconstructions remain drafts with substantial unresolved behavior. No reconstruction is published or recommended as a replacement. Real V2 bus behavior, exact failure-state transitions, adapter-specific timing and complete sensor semantics still require verification.

[Bunny Box and Happy Hare](community-projects.md) provide comparison material only. This documentation describes the original QIDI stack and does not assume or require installation of either alternative.
