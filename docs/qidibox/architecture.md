# QIDI Box architecture — scope and research map

This is a host-side research map, not a complete protocol specification. The [module inventory](../reverse-engineering/module-inventory.md) distinguishes files present from files mapped in the observed Klipper process.

The Q2 configuration and process inventory expose a host control layer with a multicolor controller, Box objects, stepper objects, communication/protocol modules and a configured Box MCU. The paths used during a particular operation and the full semantics of different Box generations still require verification.

| Research layer | Relevant observed objects or modules |
|---|---|
| Host operation / task state | multi_color_controller, box_extras |
| Box and device abstraction | box2base, box_device, box_detect |
| Transport / protocol | box485, box485_multicolor, box485_buffer, box485_rack, box_protocol |
| Physical feed / synchronization | box_stepper, box_autofeed |
| Material recognition | box_rfid and existing material metadata |

The table is a classification of research subjects, not a verified call graph. In particular, box_autofeed was not mapped in the captured process. Multiple hardware adapters may coexist in one host build without all of them being active.

Relevant evidence already published:

- [F19 feed synchronization](../19-box-sync.md): motion, presence and state observations; root cause remains open.
- [F22 state machine](f22-unload-state-machine.md): independently inspected invalid slot lookup in a secondary failure path.
- [Community implementations](community-projects.md): comparison material, including an alternative host control architecture.

Future work is to establish exact module dependencies, adapter selection, sensor polarity, state transitions and protocol semantics for the observed Box hardware. No host or MCU replacement is proposed here.
