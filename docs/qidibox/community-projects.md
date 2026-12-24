# Community references — QIDI Box

Reviewed on 24 December 2026. These independent projects are useful for understanding interfaces and possible alternatives to the proprietary host control stack. Their descriptions and claims are not validation on this project's modified Q2.

| Project | Relevance |
|---|---|
| [Bunny Box](https://github.com/Wazzup77/Bunny-Box) | Happy Hare-based alternative to QIDI's host-side Box control. The project states that the existing Box MCU can be retained; Q2 support is still in testing. |
| [Bunny Box Q2 guide](https://github.com/Wazzup77/Bunny-Box/tree/main/Q2) | Q2-specific configuration, calibration and integration requirements; changes to macros and slicer workflow. |
| [Happy Hare](https://github.com/moggieuk/Happy-Hare) | Open MMU management architecture, a useful independent model for studying synchronization, sensors and state transitions. |
| [Plus4 community customisable Box firmware](https://github.com/qidi-community/Plus4-Wiki/tree/main/content/customisable_qidibox_firmware) | Readable Python replacements and editable macros for a Plus4 implementation. Useful for comparing retry states, feed synchronization and RFID handling; not established as compatible with Q2. |
| [my_qidi_2 / Qidi_Box.md](https://github.com/elliotboney/my_qidi_2/blob/main/Qidi_Box.md) | Community Q2 configuration and reported issues; claims need independent confirmation on the installed baseline. |
| [QidiBoxKit](https://github.com/solowey1/QidiBoxKit) | Material table management, RFID payloads and slicer-profile integration; independent reference for material identifiers. |
| [Bunny Box pinout](https://github.com/Wazzup77/Bunny-Box/blob/main/qidi_box_pinout.md) | Community hardware reference for the v1 board. Check board revision and actual configuration rather than assuming compatibility. |

## Important limitations

Bunny Box describes trade-offs including lack of RFID support, stock-screen limitations, unavailable QIDI Studio synchronization and disabled vendor power-loss recovery. It also requires calibration and changes to existing configuration and slicer macros. The project is not tested with this repository's patches. Its documentation is a reference, not a deployment recommendation here.

The Plus4 source offers clues about the meaning of retry and synchronization variables. Its unloaded-slot convention must not be transferred directly to Q2's separate adapter/state-machine implementation. See [F22](f22-unload-state-machine.md) for why even an apparently valid default may be unsafe to write.

The v1 pinout's STEP/DIR labels for PC13 and PC14 differ from the Q2 hardware configuration examples in the linked projects. This discrepancy must be resolved against the actual board revision before hardware work; the pinout is not a wiring specification for every Box.

No external code, installer or firmware is incorporated. Preserve project attribution and applicable licenses. Do not run external installers or replace modules based solely on these references.
