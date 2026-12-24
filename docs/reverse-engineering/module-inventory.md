# Shared-object inventory — 24 December 2026

**Evidence:** operator-provided filesystem listing and read-only Klipper process memory-map listing on one modified Q2 (01.01.03.04 SoC package). See the [baseline](../baseline.md). Sizes are observed byte counts, not content hashes.

The search found 23 regular files ending in `.so` under the installed Klipper directory: 22 in `klippy/extras/` and one in `klippy/chelper/`. Of these, 17 appeared in the Klipper process memory map; six did not appear in that snapshot. Standard OS and Python environment libraries from the map are excluded here.

Paths below are relative to the installed `klippy/` directory. The last column is a research topic inferred from names, previous observations and the existing [Box research](../qidibox/README.md); it is not proof of each module's function.

| Relative path | Size (bytes) | Mapped at capture | Research focus |
|---|---:|---|---|
| `chelper/c_helper.so` | 336304 | Yes | Native Klipper helper; compare with upstream |
| `extras/aht20_f.so` | 953032 | Yes | Environmental sensor interface |
| `extras/air.cpython-39-aarch64-linux-gnu.so` | 335288 | Yes | Air-related interface; exact role open |
| `extras/box2base.so` | 7548424 | Yes | Box control layer |
| `extras/box485_buffer.so` | 292624 | Yes | Box buffer interface |
| `extras/box485_multicolor.so` | 7846136 | Yes | Multicolor communication layer |
| `extras/box485_rack.so` | 376616 | Yes | Rack interface |
| `extras/box_autofeed.so` | 2042352 | Not observed | Automatic feed logic |
| `extras/box_detect.so` | 1732264 | Yes | Box detection |
| `extras/box_device.so` | 5457904 | Yes | Device abstraction |
| `extras/box_extras.so` | 5363576 | Yes | Box host logic |
| `extras/box_protocol.so` | 1070128 | Yes | Protocol encoding/decoding |
| `extras/box_rfid.so` | 883064 | Yes | RFID handling |
| `extras/box_stepper.so` | 3501552 | Yes | Filament stepper control |
| `extras/buttons_irq.so` | 596112 | Not observed | Interrupt-related button handling |
| `extras/cl_interface.so` | 275064 | Not observed | Possible closed-loop interface |
| `extras/closed_loop.so` | 430656 | Not observed | Possible closed-loop control |
| `extras/cs1237.cpython-39-aarch64-linux-gnu.so` | 1029424 | Yes | ADC / sensor interface |
| `extras/heater_air_core.cpython-39-aarch64-linux-gnu.so` | 1494216 | Yes | Heater-air interface |
| `extras/hx711.cpython-39-aarch64-linux-gnu.so` | 737352 | Yes | ADC / sensor interface |
| `extras/motion_accuracy_calibration.so` | 2957496 | Not observed | Possible motion calibration |
| `extras/multi_color_controller.so` | 5538208 | Yes | Multicolor state machine |
| `extras/upgrade_motor.so` | 211544 | Not observed | Possible motor upgrade interface |

## Interpretation

- A process mapping proves a file was mapped at the instant of capture, not that any particular function was invoked or used by the connected hardware.
- An absent mapping does not prove a module is unused, redundant, obsolete or broken; imports can depend on configuration or operational state.
- The C helper and standard-derived Python extensions must not be classified as proprietary solely because they are compiled.
- Python files named `buttons_irq.py` and `closed_loop.py` were also present alongside same-named shared objects. Which implementation is selected in a particular environment requires separate verification.
- Twelve Box-related objects form the initial private offline reconstruction corpus. Other shared objects require their own investigation.

## Reproducing the inventory

Read-only commands for an established authorized SSH session; adjust the installed Klipper path if different. No restart, heating, motion or diagnostic G-code is required.

```sh
find /home/qidi/klipper/ -type f -name '*.so' -printf '%p\t%s bytes\n' | sort
```

For the mapping comparison, identify and verify the actual running Klipper PID first. On the observed Linux device, the process's `/proc/PID/maps` file was read and matching shared-object paths compared with the install-tree inventory. The read may require elevated privileges; avoid sharing the full map or other process data publicly.

Record the exact version, configuration and module SHA-256 values privately before claiming identity between installations. Do not copy vendor files into public issue reports. No firmware change or new hardware test is implied by this inventory.
