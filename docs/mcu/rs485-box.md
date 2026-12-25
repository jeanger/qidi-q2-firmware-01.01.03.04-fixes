# RS485 Box (V2) — 02.04.01.08

The report identifies an alternative addressable Box application, distinct from the Klipper-derived USB Box. The image is included in the audited SoC package but **not** part of the audited V1 USB Box hardware configuration. It was studied offline; the actual board was not inspected.

## Device-side architecture

```mermaid
flowchart TD
    H[QIDI host / BoxAdapterV2] --> B[box2base.so / box_device.so]
    B --> C[box485_multicolor.so / box_protocol.so]
    C <--> MCU[RS485 Box application]
    MCU <--> BUF[Separate Buffer application]
    MCU --> MOT[Material actuators]
    MCU --> SENS[Local sensing / material peripherals]
```

The V2 host coordinates operations and communication through native Box device, bus and protocol objects. Unlike the USB variant, the remote Box MCU implements material-operation phases, including load, unload, preloading, tag reading and feed coordination, with local state transitions. The separate Buffer supplies feedback over a peripheral link. The report describes local detection of some transport and device failures, but the complete error paths and physical effectiveness are unverified.

## Communication

The research identifies an addressed serial frame format with integrity checking, device discovery and address assignment. These are distinct from the normal Klipper MCU message dictionary interface. The report inventoried command families for discovery, material operations, sensing and status. The extended report maps additional status categories for heater state, counters, hub/inlet inputs, buffer feedback, active slot, motor/automatic-feed state, current operation and error reporting. Significant status and command semantics remain unresolved; the original frames, command IDs, register mappings and complete protocol tables are not published here.

The MCU family is inferred as GD32F30x-compatible from the binary/peripheral behavior. This is not a verified physical part marking. Do not infer firmware compatibility from the family or transport name.

## Comparison

| Area | USB Box V1 (.13) | RS485 Box V2 |
|---|---|---|
| High-level operation coordination | Host | Host plus device-side state machine |
| Feed feedback | Host handles a local switch input | Separate Buffer with local sensor evaluation |
| Local material-motion monitoring | Not identified in study | Selected motor/feed monitoring paths identified |
| Transport | Klipper MCU over USB | Addressed serial subsystem |
| Persistent state | Host slot/retry state | Device-side operational state exists; persistence not comprehensively established |

The expanded [offline report](extended-emulation-2026-12-25.md) exercised selected error paths using synthetic motor/status models. It did not validate physical loading, material motion, electrical behavior or the complete protocol. The V2 device must not be used to explain V1-specific F19/F22 incidents.

No replacement driver, installation, protocol implementation or safety certification accompanies this page. See [USB Box](usb-box.md), [Buffer](buffer.md), [host adapter map](../qidibox/architecture.md) and [validation](validation.md).
