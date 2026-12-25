# Separate RS485 Buffer MCU — 02.05.00.04

The included Buffer application belongs to the alternative V2 material-feed architecture. It is not the switch-based buffer of the V1 USB Box investigated in F19/F22.

The private report infers a GD32E230-class MCU from instruction and peripheral evidence. Physical part markings and the exact installed hardware were not checked. The analysis identifies two analog Hall sensor channels, digital inputs and serial connections to the host-side subsystem and RS485 Box. No motor actuator was identified on the Buffer itself.

```mermaid
flowchart LR
    HS[Hall / digital sensors] --> BM[Buffer MCU]
    BM --> FS[Local feedback state]
    FS --> RS[RS485 Box MCU]
    BM -. Status / configuration interface .-> H[Host]
    RS --> M[Material motors]
```

The functional division is important: the Buffer evaluates local sensor readings and communicates feedback state, while the RS485 Box performs material motion. The host can obtain status and configuration through the alternative device path. The diagram does not specify electrical wiring, thresholds, timing guarantees or an operational interface.

The report compared selected reconstructed functions with the original application in emulation. The complete mechanical mapping, real sensor noise and all command semantics remain unverified. In particular, logical feedback states are not measurements of actual filament movement unless independently related to the hardware.

## Why this matters for the V1 Q2

The V1 setup uses a local switch input and host-side compensation. It does not have the same Buffer MCU in the active material path. The zero/false Hall and photo fields seen in historical F19 status are consistent with the separate host-module finding that V1 exposes compatibility placeholders. They must not be interpreted as physical readings from this V2 Buffer.

See [RS485 Box](rs485-box.md), [USB Box](usb-box.md), [F19](../19-box-sync.md) and [validation](validation.md). No calibration command, proprietary implementation or firmware image is distributed.
