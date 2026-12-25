# QIDI Q2 stock firmware — host, native modules and MCU architecture

**Scope:** SoC package 01.01.03.04 on one modified Q2 with one V1 Box. This map summarizes the private research archive dated 25 December 2026 (architecture, host/MCU responsibilities and module interfaces). It separates observations, reported offline execution and inferred relationships. It does not describe every hardware option or establish compatibility with another printer.

## Host architecture

The original QIDI software retains the Klipper host architecture but adds native Python extensions, vendor-specific macros, UI interfaces and MCU commands. The reported upstream comparison identifies an August 2024 base (candidate revision `d7d9092a920b`); later changes are not necessarily equivalent to upstream Klipper. See [upstream comparison](../upstream-comparison/README.md).

```mermaid
flowchart TD
    UI[QIDI display / web UI / Fluidd] --> MR[Moonraker]
    MR --> WH[Klipper webhooks]
    UI -. QIDI-specific integration .-> DB[D-Bus service]
    WH --> GC[G-code dispatch]
    SD[Virtual SD / print state] --> GC
    GC --> GM[G-code moves]
    GM --> TH[Toolhead and movement planner]
    TH --> CH[c_helper.so]
    GC --> MC[multi_color_controller.so]
    MC --> BOX[Selected material adapter]
    MC --> SV[Persistent variables]
    GC --> PR[Probe and sensor objects]
    GC --> HE[Heater and fan objects]
    CH --> MCU[Configured MCUs]
    BOX --> MCU
    PR --> MCU
    HE --> MCU
```

Arrows summarize reported functional paths, not an instruction-by-instruction call graph. Dotted lines identify additional integration. The display also uses QIDI-specific services beyond the standard Moonraker interface; the full screen implementation is outside this research.

### Host responsibilities

- **G-code dispatch, macro evaluation and print state:** standard-derived Python objects plus QIDI-specific print, status and recovery logic.
- **Movement:** the host plans the toolpath and native C helpers turn the planned motion into compressed step schedules. The MCU handles timed hardware execution.
- **Material:** `multi_color_controller.so` coordinates native operations through the selected adapter; on the audited printer the V1 Box modules manage filament transport and its interaction with the extruder.
- **Probing:** `air` provides the load-cell probe abstraction and works with the configured load-cell sensor interface.
- **Environmental sensors and thermal control:** the host contains standard-derived heater/fan logic, and QIDI adds interfaces for Box humidity/temperature and other heater objects. A mapped extension is not proof of an actively controlled heater.

## MCU and peripheral boundaries

```mermaid
flowchart TD
    H[Klipper host] --> C[Native C helper / serial scheduling]
    C --> MB[Mainboard MCU]
    C --> TH[Toolhead MCU]
    C --> BX[V1 Box MCU]
    MB --> M[Motion axes / bed / chamber]
    TH --> T[Extruder / hotend / load cell / accelerometer]
    BX --> B[Slot motors / sensors / Box peripherals]
    H -. Alternate transport .-> RS[V2 RS-485 Box devices]
    MB -. Alternative motor interface .-> CL[Closed-loop motor peripherals]
```

The V1 Box is part of the ordinary Klipper MCU structure. The alternative V2 path uses separate addressable RS-485 devices and their host abstraction. The audited baseline did not establish the latter as its active adapter. The closed-loop motor stack is present but was not mapped in the captured Klipper process.

| Area | Host-side role | MCU/peripheral role | Evidence limit |
|---|---|---|---|
| Motion | Planning, input shaping, pressure advance and step scheduling | Time-driven step execution | Native helper comparison and MCU image analysis do not establish all real motion behavior. |
| Load-cell probe | Configuration, calibration and coordination with homing | Sensor sampling and trigger reporting | Complete trigger algorithm and hardware behavior are not independently validated. |
| Thermal | Target management, feedback control and supervision | Sampling, output timing, hardware-facing protection | Hardware protection circuits and full thermal behavior are unknown; this is not a safety assessment. |
| Box V1 | Material state, load/unload, synchronization, RFID orchestration | Slot motion, physical inputs and peripheral I/O | V1 path selected on the audited configuration; selected original functions tested only offline. |
| Box V2 | Sequence and device supervision | Remote Box/buffer/rack operations | Protocol helpers tested offline; complete physical device behavior unverified. |
| Closed-loop motors | Driver interface and status coordination | Remote motor device and transport | Interfaces examined; not established as active on the audited Q2. |

The later host research archive includes message dictionaries recovered from three MCU images, not full original MCU source. A separate [MCU study](../mcu/README.md) reports reset-handler emulation of all five application images from the package. It confirms the architectural split between the host-controlled USB Box and alternative autonomous RS485 devices; no physical hardware behavior is verified. Earlier host-side analysis also inventoried vendor-specific command families for the CS1237 and HX711 sensor interfaces, FM17550 RFID, motor communication, IRQ buttons and LED control. Presence of an interface establishes a dependency, not its complete semantics or the presence or absence of hardware protection.

## Coupling and portability

The research reports dependencies on named Klipper objects, native/vendor macros, material tables and persistent variables. Moving or renaming an object may change behavior even if a Python or macro file is syntactically valid. The UI can also receive partial status updates through Moonraker rather than a complete hardware state. The QIDI recovery path includes coupling to Moonraker's database structure; no alternate schema or recovery workflow has been validated.

A host-only upgrade to arbitrary upstream Klipper is therefore not a drop-in replacement. Upstream support for a similarly named sensor or feature does not imply matching MCU commands or state semantics. This is a dependency statement, not a recommendation to flash or replace firmware.

## Related documents

- [MCU firmware architecture and validation](../mcu/README.md)
- [All native modules and evidence levels](module-inventory.md)
- [Box V1/V2 architecture and dependency map](../qidibox/architecture.md)
- [Host interfaces, state and events](interfaces.md)
- [Methodology and verification limits](methodology.md)
- [25 December findings update](research-update-2026-12-25.md)

No original vendor binaries, reconstructed source, raw device data, wiring specification or installation procedure is distributed. Safety-sensitive findings remain subject to [private reporting](../../SECURITY.md).
