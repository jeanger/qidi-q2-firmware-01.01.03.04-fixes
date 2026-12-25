# Extended MCU emulation and upstream comparison — 25 December 2026

**Documentation only.** Sanitized summary of the expanded private MCU research for Q2 SoC package 01.01.03.04 (NA). No hardware test, firmware change or independent execution of the archived emulator suite was performed for this update. The original images and reference build are not in the supplied results archive. The report lists 38 MCU research entries and 209 passing emulator tests; these are neither 38 verified product defects nor 209 hardware tests.

## Scope

| Application | Version | Role |
|---|---|---|
| Mainboard | 02.01.01.09 | Klipper-derived motion and local I/O |
| Toolhead | 02.02.01.08 | Klipper-derived extruder, sensing and heater I/O |
| USB Box | 02.03.01.13 | Klipper-derived peripheral; V1 host owns material state |
| RS485 Box | 02.04.01.08 | Separate V2 device-side material state machine |
| Buffer | 02.05.00.04 | Separate V2 feedback device |

Only the first three match the versions reported for the investigated single-USB-Box configuration. Package inclusion does not establish that alternative hardware is installed. See [inventory](firmware-inventory.md).

## Comparison of USB Box with upstream Klipper

The private study compares a feature-matched build of upstream Klipper at revision `589bd64ce` with the USB Box .13 application. The comparison uses the same reported compiler version and follows reachable machine-code paths. The categories are the report's classifications; the original build and code comparison are not distributed.

| Classification | Functions |
|---|---:|
| Byte-identical to reference | 65 |
| Only constants differ | 31 |
| Differing instructions/error-text identifiers, assessed as equivalent | 24 |
| Reported behavior or setup differences | 9 |
| Total compared by name | 129 |

The final 33-function group splits into 17 equivalent error-text identifier shifts, seven equivalent instruction-selection/order changes and nine changes in behavior or setup. Approximately 63% of the application code area was covered. Unmatched areas include vendor-specific RFID, USB, interrupt-driven input handling, reset logic and compiler-merged tasks. Selected uncovered interfaces were exercised behaviorally, not exhaustively compared. A matching instruction sequence is not a guarantee of equivalence for untested inputs.

Not all nine differences are defects: some concern initial switch reporting, allocation or peripheral configuration. Differences in failure handling and timing are under private safety review; no fault-injection method, bypass, patch offsets or reconstructed code is published.

## Cross-board findings and limits

| Topic | Reported evidence | Limitation |
|---|---|---|
| USB Box input initialization | Original firmware sends an initial input level during standard input configuration in the synthetic model; standard input reports support repeated delivery. | Host processing, actual configuration, electrical signal and communication behavior remain to be verified on hardware. |
| Mainboard and toolhead | Extended emulation of normal motion, device responses and selected failure paths; several vendor-specific interfaces identified. | Motion timing and error handling differ from upstream in selected cases; no physical motion artifact attributed to them. |
| Older application images | Comparison reports a change in handling certain motion-queue errors in newer images. | No evidence that this condition occurred on the investigated printer; details reserved for private vendor coordination. |
| Toolhead load-cell path | Synthetic CS1237 converter interface exercised with normal readings and abnormal responses. | No actual force, noise, probe accuracy or electrical timing measured; abnormal-response findings need private review. |
| Bootloaders | Additional community mainboard/toolhead dumps examined from reset in separate synthetic models. | Not a read-back of installed boards; physical recovery, compatibility and update integrity not established. No flashing procedure provided. |
| RS485 Box and Buffer | Status-field assignments and additional material-operation/error states investigated with synthetic inputs. | Some status fields and accepted commands remain unresolved; no V2 hardware validation; not relevant to the specific V1 F19/F22 events. |

The archive reports normal motion behavior and selected functioning protection mechanisms as well as differences in error handling. It does not establish that the firmware is categorically unsafe or that all reported issues occur on every printer.

## What this means for F22 and F19

- [F22](../22-box-unload-recovery.md): host persistence and reported hub input are separate. Initial input reporting in the USB MCU model makes a purely stale input after reconfiguration less compelling, conditional on correct host handling. It does not prove a faulty physical switch. The corrected host study places the affected inlet transition during retraction, not before unload.
- [F19](../19-box-sync.md): no actual V1 filament-motion measurement was identified. Commanded motor motion is not a measurement of material movement. No MCU timing, queue or communication failure has been established as the cause of the historical incident.
- The V2 autonomous motor/feedback architecture cannot be extrapolated to V1. No alternative host or MCU firmware is required or installed by this project.

## Validation and disclosure

The prior report listed 110 passing emulator tests; the expanded report lists 209. These are successive reported suite snapshots, not additive. Four selected reconstructed functions were compared against original machine code over 20,000, 5,000, 500 and 1,000 cases respectively. See [validation](validation.md) for limitations; actual GPIO noise, USB bus errors, motor/filament dynamics, power supply, board-specific timing and thermal behavior are not captured by these models.

Public documentation includes original prose, aggregate results, firmware version identifiers and public upstream references. It excludes vendor originals, .so files, firmware images, reconstructed or decompiled source, machine-readable protocol dumps, raw device data and identifying information. Safety-sensitive fault details should be verified and reported privately through [SECURITY.md](../../SECURITY.md). No migration, flashing or physical fault test is proposed.
