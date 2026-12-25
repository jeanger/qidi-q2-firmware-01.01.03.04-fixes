# MCU emulation — verification and limits

The separate private MCU research archive dated 25 December 2026 reports the use of Unicorn 2.1.4 and purpose-built peripheral models to execute five original application images from their own reset handlers. A reference upstream Klipper build was also run in a common synthetic USB Box model. No original application image, test harness, protocol dump, reconstructed C code or emulator runtime is redistributed here.

This documentation summarizes reported results; it did not run the original MCU images or independently execute the archived tests. No physical printer was contacted and no device was flashed.

## Evidence classes

| Level | Meaning in the private report |
|---|---|
| 1 | Candidate interpretation / hypothesis |
| 2 | Static inspection |
| 3 | Selected control-flow evidence |
| 4 | Behavior observed in synthetic MCU emulation |
| 5 | Selected reconstructed function compared with original machine code |
| 6 | Physical hardware validation — none in this study |

The earlier report recorded 110 passed tests; the expanded archive reports a final full run of **209 passed tests** on 25 December 2026. These are successive suite snapshots, not additive. The expanded function comparison covers 129 named USB Box functions, approximately 63% of the code area. See [extended emulation and upstream comparison](extended-emulation-2026-12-25.md). These are reported results, not public independent repeats or tests of the actual printer.

Four selected reconstructed functions were compared with the original machine code. The comparison groups reported 20,000, 5,000, 500 and 1,000 cases respectively without observed differences in those cases. They cover selected USB Box scheduling/input behavior and V2 Buffer feedback/frame handling; they are not whole-firmware equivalence. The underlying safety-relevant implementation details and reconstructed source are not published.

## Limits of the models

| Area | What was modelled | What remains unknown |
|---|---|---|
| CPU | Instruction execution and estimated time | Flash waits, exact timing, physical MCU performance |
| Communication | Synthetic USB/UART and frame handling | Real cable/bus signal errors and electrical conditions |
| GPIO/ADC | Idealized signal levels / supplied readings | Sensor noise, bounce, wiring defects and real analog values |
| Motor/filament | Commanded/event-level state | Actual motor driver behavior, force, slippage, lost steps and jams |
| Peripherals | Selected RFID/environmental interfaces | Physical transducer and radio behavior |
| Load-cell/hotend-converter devices | Expanded synthetic CS1237 model; hotend converter not comprehensively modelled | Real probing, physical accuracy and temperature-sensor interactions |
| Flash/bootloader | Not validated on the device | Full installed identity and recovery behavior |

The study describes application-level firmware, not a physical circuit design. Device status is not a substitute for observing actual extrusion, physical filament position or hardware behavior.

## Relationship to the earlier host study

The earlier private Q2 host research exercised selected Cython module paths with synthetic Klipper/MCU objects and inspected historical device logs. This MCU study is a separate layer of evidence. A public Plus4 host source comparison also contributes to the later F22 interpretation, but those host-side statements are not findings produced by executing the MCU images.

- F22: the MCU/host state separation supports the earlier stale host-marker result. The saved runout-counter increment is not proof of a spool end during printing. Corrected host-module tests fit the inlet opening during unloading; the original slicer command and physical cause remain unknown. Physical cause remains open.
- F19: the lack of actual filament-motion feedback on the examined USB Box is consistent with the observed silent loss, not an established cause. The earlier report covered the whole historical print; the later MCU bug-analysis discussion uses a narrower log excerpt. There is no established timing/communication cause in the available device evidence.
- The V2 RS485 and separate Buffer images are package variants, not the active USB Box configuration.

The host and MCU comparison reports identify different candidate upstream bases. The host candidate is August 2024; the subsequent MCU comparison reported June 2024. They concern different compilation targets and should not be collapsed into a claim of a single exact source revision.

See [host methodology](../reverse-engineering/methodology.md) and [MCU inventory](firmware-inventory.md). Safety-sensitive findings remain private under [SECURITY.md](../../SECURITY.md); no deliberate hardware fault testing is proposed.
