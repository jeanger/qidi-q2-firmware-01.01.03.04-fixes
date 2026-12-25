# QIDI Q2 — MCU firmware research (25 December 2026)

This research area extends the [Klipper host architecture](../reverse-engineering/system-architecture.md) below the host/MCU boundary. It summarizes a separate private examination of five application images supplied with QIDI Q2 SoC package 01.01.03.04 (NA). The audited device is a modified Q2 with one USB-connected V1 Box.

The report describes original machine code executed from its reset handler in synthetic MCU environments and comparison with upstream Klipper. No physical printer was connected, no MCU was flashed, and no new hardware validation was performed. These results have not been independently repeated here.

## Firmware families

```mermaid
flowchart TD
    H[QIDI Klipper host] --> MB[Mainboard - 02.01.01.09]
    H --> TH[Toolhead - 02.02.01.08]
    H --> USB[V1 USB Box - 02.03.01.13]
    H -. Alternate architecture .-> RS[V2 RS485 Box - 02.04.01.08]
    RS <--> BF[V2 Buffer - 02.05.00.04]
    MB --> M[Motion axes / bed / chamber]
    TH --> T[Extruder / sensing]
    USB --> B[Slot actuators / inputs / peripherals]
```

All five application images are present in the package. Only the mainboard, toolhead and V1 USB Box match the audited printer's reported MCU versions. Package presence is not proof of installation or active hardware. The V2 RS485 Box and separate Buffer are **not** the audited V1 configuration.

## Key architecture result

The V1 USB Box is a Klipper MCU peripheral, not an autonomous material-state controller. In the examined version, the host owns slot associations, native load/unload operation state, retry logic and persistent variables. The MCU implements timed I/O and peripheral communication. In contrast, the RS485 Box and its separate Buffer contain their own material and feedback logic.

This distinction explains why interpreting V1 status fields as V2 hardware measurements is misleading. It also narrows the source of a stale loaded-slot indication: logical material state belongs to the host, although underlying sensor and hardware problems remain possible.

## MCU research documents

- [Firmware inventory](firmware-inventory.md) — five versions, image size, CPU family, interfaces and evidence of the active baseline.
- [USB Box (V1)](usb-box.md) — host-owned state, sensor feedback and relation to F19/F22.
- [RS485 Box (V2)](rs485-box.md) — alternative autonomous architecture and communication.
- [Separate V2 Buffer](buffer.md) — feedback module and distinction from the V1 switch.
- [Mainboard](mainboard.md) — Klipper-based motion and peripheral integration.
- [Toolhead](toolhead.md) — local extruder/sensor I/O and load-cell integration.
- [Extended emulation and upstream comparison](extended-emulation-2026-12-25.md) — reported 209 tests, 129 named USB Box functions, cross-board findings and limits.
- [Emulation and validation](validation.md) — evidence classes, reported tests, model limitations and reconciliation with host research.

See [Box host architecture](../qidibox/architecture.md), [host interfaces](../reverse-engineering/interfaces.md) and [F19](../19-box-sync.md)/[F22](../22-box-unload-recovery.md) for the corresponding upper layers.

The objective remains selective diagnosis of the original QIDI firmware. Bunny Box, Happy Hare, Valve Oil and mainline projects are references, not deployment recommendations. No application/bootloader image, protocol dump, reconstructed C code, private hardware data, fault-injection instructions or executable patch is published. Potential safety-sensitive results are retained for private verification and coordinated reporting under [SECURITY.md](../../SECURITY.md).
