# QIDI Box research checkpoint — 26 December 2026

**Publication update — 27 December 2026:** The [experimental RFID module snapshot](../../experimental/box-rfid/README.md) is now published as source and supplied binary, with manual integration and emulation notes. This does not revise the historical results below, establish artifact equivalence with every candidate, or approve hardware deployment. Private fixtures, vendor inputs and raw logs remain unpublished.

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
| RE-051 — runout before tool change | Original host shutdown reproduced in four modeled cases. Isolated experiment avoided the exception in all four. Correct ordinary error handling, continuation and paired comparisons were recorded. | Operator-run host simulation; later private device startup reached ready with the extension active and zero attribute accesses. No physical runout test or release candidate. See the [detailed report](re051-auto-reload-tool-change.md). |
| RFID read-event attribution and replacement feasibility | Private simulator report: original 2/4, prototype 4/4. Initial physical startup reached ready; subsequent print-start operation failed and the operator reported Box LED loss requiring a power cycle. | **Earlier hardware trial failed; prototype withdrawn.** Original module restored and loaded; Klipper ready. Later operator-reported partial hardware observations are recorded separately below; complete print and resolution of the earlier failure are unverified. |
| MCU firmware | Five application images examined; the private MCU report lists 38 entries and 209 passing emulator tests. | Reported emulation results, not physical hardware tests or 38 verified product defects. See [extended MCU report](../mcu/extended-emulation-2026-12-25.md). |

The counts in this document overlap with the existing F/RE/MCU registers and with earlier tests. They must not be added together to calculate a number of confirmed defects.

## RFID replacement prototype — failed hardware trial and verified rollback

A separate private investigation explored the host RFID component and a replacement prototype with a Python-facing interface and a native Rust component. The motivation was to investigate event ordering and attribution of overlapping RFID operations. The private simulator report reproduced incorrect association of overlapping read events in the original implementation. The prototype met all four researcher-defined cases, compared with two for the original. These are reported fixture results, not an independent hardware RFID benchmark.

The operator tried the private prototype on the modified Q2. Process inspection recorded the replacement native component loaded. The first status query was still in startup. A later Moonraker status response on 26 December reported Klipper ready, with subsequent standby log entries showing ongoing communication with the mainboard, toolhead and V1 Box. The recorded heater targets were zero.

**Subsequent hardware trial failed. The experimental RFID replacement is withdrawn.** During a print-start attempt, the printer displayed `Internal error on command:"BOX_PRINT_START"` with code `QDC_100_005_015_001`. The operator also reported that all Box LEDs went out and a power cycle was necessary to recover the Box. The display evidence confirms the host command error; the LED and recovery observations are operator-reported. The exact exception path and cause of the Box losing normal operation have not been established. The failure occurred with the replacement in use, but this alone does not establish a Rust implementation defect, hardware damage, or the cause of the original F22 hub-input issue.

The operator stopped the hardware trial and restored the original RFID module. Both saved original copies matched the known original SHA-256. The two replacement files were moved out of the active module directory, the original was restored with byte comparison, and Klipper was restarted. Subsequent Moonraker status was ready. The active RFID directory listing and process mappings showed only the restored original vendor RFID module. No other patch was changed by this rollback procedure.

This establishes successful rollback at the file identity, loaded-module and host-readiness level. No post-rollback physical print or RFID function test has been established. The earlier ready result with the replacement and the passing simulator tests clearly did not establish runtime compatibility. That in-printer trial is classified as failed. The subsequent operator update below does not change this classification or approve the prototype for deployment.

The prototype source, binaries, protocol reconstructions, build artifacts and device logs are not published. No original vendor component or replacement is supplied by this report.

## RFID follow-up — operator-run comparison and later device observations

**Status: offline correction demonstrated; subsequent hardware observations are encouraging but incomplete. The earlier failed trial and verified rollback above remain part of the record. No public installer or release is approved.**

### Common offline comparison

The operator compared the original RFID module with the experimental Python/Rust replacement in the local ARM64 file-mode Klipper lab. Both trees used identical test scripts and physical-model fixtures, with the original Klipper reactor and G-code mutex. The baseline load/unload comparison had identical final state, modeled motor instructions, sensor transitions, and event times.

An early delay sweep used a mock attached to an attribute of the original RFID implementation that the replacement no longer reads. Its candidate results are invalid as a test of valid-tag handling. The corrected `rfid_common` scenario intercepted the shared MCU query interface in both implementations and selected simulated tag data from the modeled feed movement rather than from the RFID object's internal slot field. The model's slot inference is an assumption, especially around the first query after a slot transition; the recorded counters are mock classifications, not direct physical-reader measurements.

The operator ran four paired cases on 25–26 December. The new-format simulated tags expected material/color QFA05/FF8000 for 1A and QFA02/0080FF for 1B. A slot without a tag was expected to retain its previous QFA91/FFFFFF values.

| Simulated tags | Original | Replacement | Mock calls grouped by modeled slot (both variants) |
|---|---|---|---:|
| Both valid | Pass | Pass | 4 / 2 |
| Only 1A valid | Pass | Pass | 4 / 100 |
| Only 1B valid | Fail: timeout attributed to 1B | Pass: timeout attributed to 1A | 84 / 2 |
| Neither valid | Fail: two timeouts attributed to 1B | Pass: one each for 1A and 1B | 84 / 100 |

In all eight runs, material and color matched expectations, previous values were retained on missing tags, and Klipper remained ready. This isolates an incorrect timeout attribution in the original implementation under the tested overlapping insertion model. It does not demonstrate incorrect material assignment in the original, nor a general guarantee of replacement correctness. A separate sequential RFID integration fixture passed on both versions, including successful decoding and timeout preservation. A startup traceback in the lab was traced to an absent Git executable during version lookup, followed by normal startup; the fixture runner also returns zero on failed checks, so the structured check results were inspected explicitly.

### Later device evidence — 26 December

The operator subsequently reported successful filament loading with the replacement and provided a live log excerpt during a print attempt. This is separate evidence from the earlier failed print-start trial. The exact deployed artifact identity at the time of this later excerpt was not independently rechecked in that excerpt. The initial candidate installation had matching transferred file hashes, a successful core import in the printer's Klipper Python environment, and a process mapping of the replacement native component followed by a Moonraker ready response.

Selected observations from the later log (local printer time):

| Time | Recorded observation |
|---|---|
| 11:00–11:03 | Several filament flows completed successfully. |
| 11:02:51 | `1D did not recognize the filament` |
| 11:03:45 / 11:04:55 | `Unrecognized label read in 1B` and `Unrecognized label read in 1A` |
| 11:06–11:08 | Extruder reached its requested temperature; buffer initialization and a subsequent flow completed. |
| 11:08:43 | SD print started; status changed to `print_start`. |
| 11:09:07 | Startup preparation continued to a weight-sensor log entry. |

These observations support successful host/Box communication, ordinary loading, and handling of timeout/unrecognized-label paths during this reported run. They do not establish that the timeout was assigned to the correct physical slot without a controlled insertion record, or that a genuine valid tag was recognized on hardware. The excerpt ends during print preparation; a completed print, full tool-change sequence and final unload are not yet established. Transient stepper-driver status warnings appeared in the excerpt and cleared on the following reads; their cause and relationship to the RFID work are not established. This report does not propose a motion or electrical change.

The earlier `BOX_PRINT_START` failure and reported Box LED loss must not be discounted by startup or partial-operation success. The later observations do not establish that the earlier failure is resolved. The candidate remains experimental and unpublished. Stale MCU replies across overlapping callbacks and controlled real-device RFID behavior remain unverified. No private device logs, proprietary files, replacement code or binaries are provided here.

## What can be concluded

The research has identified concrete host software defects and limitations, including cases reproducible in the original native modules offline. It has also established a reusable approach for investigating them without deliberately provoking faults on a live printer. The operator's separate laboratory runs strengthen selected findings, especially RE-051 and the F12 Box lifecycle, while leaving the underlying simulation assumptions and physical behavior open.

A software exception can be corrected in a model without resolving a different physical failure. In particular, the F22 input remains a separate hardware/input-path diagnosis and F19 has no established root cause. The distinct evidence levels are intentional: a report, successful synthetic run, successful device startup and successful real-world operation are different results.

This checkpoint is intended to leave the investigation understandable and reviewable without requiring further experiments by the operator. Existing documentation remains available for vendor and community review. No new installer, source code, firmware image, raw protocol data, private device identifiers, or recovery commands are included.

For existing observations and reproducibility information, see the [Box research index](README.md), [research register](../reverse-engineering/findings.md), [offline host laboratory](offline-test-environment.md) and [safe reporting policy](../../SECURITY.md).
