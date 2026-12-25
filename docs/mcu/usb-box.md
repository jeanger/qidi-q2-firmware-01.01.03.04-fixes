# USB Box MCU (V1) — 02.03.01.13

Scope: the Klipper-derived USB Box application matching the MCU version reported on the single audited Q2. Functional map based on the separate private MCU inventory, architecture and state-machine report, plus the earlier Q2 host-module study. No physical test or new recovery procedure is provided.

## Division of work

```mermaid
flowchart TD
    UI[QIDI UI / Moonraker] --> C[multi_color_controller.so]
    C --> E[box_extras.so]
    E --> S[box_stepper.so]
    C --> V[Persistent host variables]
    S --> K[Klipper MCU communication]
    E --> K
    K --> U[USB Box MCU]
    U --> P[Slot motors / inputs / RFID / Box peripherals]
    P --> U
    U -. Input/status messages .-> K
    K -. Sensor feedback .-> E
```

| Responsibility | Host | USB Box MCU |
|---|---|---|
| Logical slot association and load/unload/retry task state | Controller and V1 modules | No corresponding material state was found in the examined image |
| Persistent loaded slot and retry context | Host persistent variables | Not a persistent slot database |
| Feed compensation | V1 Box host logic | Executes planned motor commands |
| Slot, hub and buffer sensing | Interprets reported signals and coordinates operations | Samples configured physical inputs |
| RFID | Interprets material metadata | Peripheral communication |
| Thermal integration | Host target and control logic | Sensor and output I/O |

The report models the firmware's internal top-level lifecycle as unconfigured, configured and shutdown. It does not expose a second independently persistent material-slot state. This distinction applies to the examined V1 application only, not to the autonomous [RS485 Box](rs485-box.md).

## Sensor feedback boundary

The report identifies a host-mediated relationship between physical hub/toolhead sensors and the logical endstop signals used by Box motion. The logical signal and actual physical sensor may therefore be different observations at different times. This architectural distinction is relevant to diagnostics but does not establish a hardware fault, timing guarantee or safe way to alter the signal.

The expanded MCU test report describes initial switch-level reporting during configuration and repeated reporting on the standard input path in the synthetic model. The fourth host pass reports that initial raw input messages are logged separately from interpreted status; the initial host state is ambiguous until relevant input is evaluated. See [V1 state model](../qidibox/v1-state-model.md) and [extended emulation](extended-emulation-2026-12-25.md). This does not establish electrical reliability.

The V1 buffer is a switch-based input handled by the host. The V2 separate Hall-sensor Buffer is not used in this setup. No encoder-based measurement of actual filament transport was identified in the USB Box implementation/configuration studied here. Commanded motor movement is not proof that the material moved.

## F22 — stale slot state

The earlier Q2 native-module analysis showed that the V1 loaded-slot marker can remain in persistent host state after a failed unload. The separate MCU report supports the host/state division: a Box MCU reset does not clear host-persisted material information.

The later report compares the QIDI Q2 failure with public Plus4 host source. Its reported interpretation of QDE_004_009 (hub detected filament but did not subsequently clear) is consistent with the earlier Q2 original-module emulation. Plus4 code is corroborating evidence, not proof of identical Q2 implementation. The saved runout-counter increment does not establish a spool end during printing. The corrected original-Q2-module study fits the inlet becoming empty during unloading; the exact slicer end command remains unknown. The physical reason for that transition or a subsequent occupied-hub indication is still not established.

The V1 text-log/API polarity difference established in the separate Q2 offline study explains why the apparent discrepancy was not proof of a stuck sensor. The fourth-pass historical startup reports strengthen the case for a persistent hub input-level problem, not solely a stale logical state. The component cause is unresolved. No new recovery procedure has been validated, and the previous manual state reset remains withdrawn. See [F22 history](../22-box-unload-recovery.md) and [state-machine research](../qidibox/f22-unload-state-machine.md).

## F19 — silent extrusion loss

The MCU study found no established origin of the F19 failure. It clarifies why ordinary step execution and normal communication status do not demonstrate physical extrusion. The V1 Box does not implement the autonomous material-motion detection studied on the alternative RS485 architecture.

The earlier device-log analysis and native-module tests remain necessary: a toolhead-side obstruction or loss of Box feed correction are still candidates. The earlier stale compensation and aborted-unload mechanisms were excluded for that historical incident by the recorded host restart. See [F19](../19-box-sync.md).

The new study also includes abnormal motion/communication behavior investigated in emulation; detailed safety-sensitive results remain private pending review. None has been attributed to the recorded failure.

## Limits

The report's emulated USB, GPIO and peripheral models do not simulate actual filament transport, motor drivers, sensor noise or physical jams. The version examined is .13; the later .21 community-researched firmware was not supplied. No flashing, pin reassignment, direct movement commands or replacement firmware is proposed.

See [Box host structure](../qidibox/architecture.md) and [validation](validation.md).
