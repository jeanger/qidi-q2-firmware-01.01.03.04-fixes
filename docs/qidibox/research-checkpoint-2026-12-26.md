# QIDI Box research checkpoint — 26 December 2026

**Documentation only.** This checkpoint consolidates the work completed so far on the QIDI Q2 host and V1 USB QIDI Box. It records observations, reported research results and remaining uncertainty. It does not release a new patch, replacement firmware or installation procedure.

The examined baseline is one modified Q2, SoC package 01.01.03.04 (NA), with V1 USB Box application 02.03.01.13. Matching version strings alone do not prove identical host software or hardware. Independent stock-printer validation and other configurations remain outside the scope.

## What the architecture research established

The V1 USB Box is controlled substantially by the Klipper host. The host manages the material and slot states, coordinates the slot motors and processes inlet, hub and toolhead signals. The separate RS485 Box and Buffer applications have different control boundaries. The presence of a module in the firmware package does not prove that the loaded configuration uses it.

A motor command or an active synchronization flag cannot establish that filament actually reached the nozzle. Some public status fields in the examined V1 compatibility interface are placeholders rather than direct sensor measurements. Actual sensor reports, API representations and persisted slot markers must be interpreted separately.

See [architecture](architecture.md), [operation flows](operation-flows.md), [V1 state model](v1-state-model.md), [Buffer control](buffer-control.md) and [MCU research](../mcu/README.md).

## Host event ordering and extensions

The fifth private research pass examined interactions between G-code execution, asynchronous sensor callbacks, timers and shared Box states. A serialized G-code command stream does not prevent state changes while the reactor yields during a wait. The reported tests demonstrate that the order of these events can matter even when there is no second simultaneous G-code command.

The research report describes 15 reproduced overlap cases (RE-050–064), 12 suspects not reproduced or refuted within the tested conditions, and five theoretical cases. These are counts from a private modeled research suite; they are not 15 independently verified hardware defects. The operator separately repeated selected cases, especially [RE-051](re051-auto-reload-tool-change.md), in the local ARM64 test environment. The full fifth-pass suite was not independently repeated during that checkpoint.

For a broad experimental correction, the private report recorded 38 of 42 research-defined expectations met, compared with six for the original modules. All 22 selected no-defect comparisons were reported identical with that standalone experiment. Combining the experimental extensions changed five of those comparison results. These observations are a reason to keep candidate changes separate. They are not a recommendation to deploy the broader experimental correction, nor a certification of its safety. More detailed safety-sensitive findings are intentionally excluded from this public report.

Earlier extension work demonstrated that selected original native modules expose Python-level classes and methods which can be wrapped by separate extensions. Configuration load order, exact native module identity and in-process restart cleanup are significant. A live host class change may survive removal of a configuration section unless the extension restores the original behavior. The [fourth-pass report](../reverse-engineering/phase4-patchability.md) and the [offline laboratory guide](offline-test-environment.md) document these constraints.

## Recorded outcomes and evidence levels

| Area | Result | Status and limitations |
|---|---|---|
| F19 — silent extrusion loss | Existing device incident; host movement continued when material delivery failed. Static and historical evidence narrows several explanations. | Root cause is unresolved; toolhead-side feed resistance remains a hypothesis. No approved fix. |
| F22 — unload and hub input | Historical raw startup input was low in five recorded starts after the incident, versus high in 30 of 31 earlier starts. The reported physical path was empty. | Supports persistent input-path trouble; does not distinguish switch, obstruction, wiring or board. No validated hardware repair. |
| F22 — separate invalid-slot condition | An invalid saved slot name reached an invalid object lookup and caused a secondary shutdown after a manual state edit. | Separate software defect, not the cause of the original unload failure. The earlier reset remains withdrawn. |
| F12 — native variable persistence | Selected native writers bypass the existing atomic Python writer. A private Box-specific experiment retained an unrelated section, matched the synthetic load's recorded writer sequence and passed internal restart/removal checks. | Other writers, interruption durability, uncoordinated write paths and real storage behavior are untested. The existing public Python F12 change and the private Box experiment have different scopes. |
| RE-051 — runout before tool change | Original host shutdown reproduced in four modeled cases. Isolated experiment avoided the exception in all four. Correct ordinary error handling, continuation and paired comparisons were recorded. | Operator-run host simulation; no physical runout test, no release candidate. See the [detailed report](re051-auto-reload-tool-change.md). |
| RFID read-event attribution and replacement feasibility | Private simulator report recorded two of four expected outcomes for the original module and four of four for a replacement prototype. A device startup after experimental replacement was subsequently observed. | Reported simulator result plus limited physical startup evidence; actual tag handling and print behavior remain unverified. See below. |
| MCU firmware | Five application images examined; the private MCU report lists 38 entries and 209 passing emulator tests. | Reported emulation results, not physical hardware tests or 38 verified product defects. See [extended MCU report](../mcu/extended-emulation-2026-12-25.md). |

The counts in this document overlap with the existing F/RE/MCU registers and with earlier tests. They must not be added together to calculate a number of confirmed defects.

## RFID replacement prototype — limited device startup observation

A separate private investigation explored the host RFID component and a replacement prototype with a Python-facing interface and a native Rust component. The motivation was to investigate event ordering and attribution of overlapping RFID operations. The private simulator report reproduced incorrect association of overlapping read events in the original implementation. The prototype met all four researcher-defined cases, compared with two for the original. These are reported fixture results, not an independent hardware RFID benchmark.

The operator subsequently tried the private prototype on the modified Q2. The earlier process inspection recorded the replacement native component loaded. The first status query was still in startup. A later Moonraker status response on 26 December reported Klipper ready, with subsequent standby log entries showing ongoing communication with the mainboard, toolhead and V1 Box. The recorded heater targets were zero.

This is evidence that the tested host could finish initialization with the experimental component in place. It does not establish that it reads tags correctly, attributes a tag to the right slot on actual hardware, preserves compatibility with every tag or controller, or supports reliable printing. No physical RFID tag read, multiple-tag conflict test, print, long-duration run or rollback verification is established by the available output. No production deployment is recommended and no claim is made about the printer's current component state after this observation.

The prototype source, binaries, protocol reconstructions, build artifacts and device logs are not published. No original vendor component or replacement is supplied by this report.

## What can be concluded

The research has identified concrete host software defects and limitations, including cases reproducible in the original native modules offline. It has also established a reusable approach for investigating them without deliberately provoking faults on a live printer. The operator's separate laboratory runs strengthen selected findings, especially RE-051 and the F12 Box lifecycle, while leaving the underlying simulation assumptions and physical behavior open.

A software exception can be corrected in a model without resolving a different physical failure. In particular, the F22 input remains a separate hardware/input-path diagnosis and F19 has no established root cause. The distinct evidence levels are intentional: a report, successful synthetic run, successful device startup and successful real-world operation are different results.

This checkpoint is intended to leave the investigation understandable and reviewable without requiring further experiments by the operator. Existing documentation remains available for vendor and community review. No new installer, source code, firmware image, raw protocol data, private device identifiers, or recovery commands are included.

For existing observations and reproducibility information, see the [Box research index](README.md), [research register](../reverse-engineering/findings.md), [offline host laboratory](offline-test-environment.md) and [safe reporting policy](../../SECURITY.md).
