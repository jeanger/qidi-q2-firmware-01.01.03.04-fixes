# F19 — Box buffer and filament synchronization (investigation only)

**Open investigation, not a patch.** One Q2 with one Box, firmware 01.01.03.04; follow-up observations 18–19 December 2026. Preserve all filament and thermal protection functions.

## Observations

- Multiple historical prints logged buffer state error / automatic reset followed by successful initialization. A print on 18 December paused with QDE_004_013 (wrapping detected). The operator found no obvious tangle. An invalid stepper name in PAUSE was diagnosed separately as [F18](../patches/pause/README.md).
- After F18 was reportedly installed, a print with SUNLU High Speed PLA+ from physical slot 3 (slot2), nozzle 230 °C, bed 60 °C and lid open about 10 cm stopped extruding after an estimated 20–30 layers. Motion continued with no automatic pause; the operator cancelled. Extracted filament showed waves and gear impressions over several centimetres. The tip toward the nozzle was identified by the operator. Exact deformation location within the feed path was not established.
- The final five pre-cancel statistics lines (00:36:48–52 on 19 December) showed nozzle 229.7–230.2 °C, bed 59.9–60.0 °C, chamber 37.1–37.3 °C, Box 37.7 °C with target zero, host ~48 °C, THR MCU 45.5 °C. No increase in retransmissions within that five-second sample, no invalid bytes, movement queue ~3.1–3.5 s, and print_stall unchanged at 1. This motion queue is not the physical Box buffer. These readings do not establish conditions at the onset of the extrusion failure.
- At 00:36:53 the SD print ended; at 00:37:06 the normal cancel sequence disabled motors and returned to ready. The later filament sensor still detected material but was disabled (consistent with CANCEL_PRINT). Post-cancellation state cannot establish its state during the failure.
- The motor is named slot2, with status object box_stepper slot2; loaded_slot, last_load_slot and saved slot_sync were observed as slot2. A later idle status showed runout_button 0, RFID state 0. No continuous measurement of physical filament transport was available.

## Architecture evidence and hypotheses

The installed box.cfg configures four stepper channels with a shared rotation_distance of 13.6 and a buffer input on mcu_box1 PB0 with pull-up. Compiled Box modules are loaded, including box_extras, box_stepper, box485_buffer and multi_color_controller. box_autofeed.so exists on disk but was not mapped in the observed Klipper process; this alone does not establish a fault. Visible symbols include buffer_button_callback, _buffer_response_timer, init_sync_buffer_state, slot_sync and sync_print_time. The proprietary implementation is not established by symbol names. The standard extruder supports synchronization via trapq, but this was not demonstrated for the Box stepper. The public box_extras.buffer Hall/photo fields were all zero/false with empty version in idle captures; they may reflect a different hardware interface. Do not infer sensor failure from these fields.

Possible causes include heat creep/partial obstruction, spool or PTFE resistance, Box feed versus extruder mismatch, and firmware state transitions. Previous patches are not proven innocent: F12 modifies persistence semantics and F17 uses native commands, so exclude interactions through comparison, not speculation. F18 only changes PAUSE; no evidence of a prior pause during the silent-loss print.

Related independent community reports:
- [QIDI Q2 issue #19](https://github.com/QIDITECH/QIDI_Q2/issues/19) describes failed Box feed and continued print motion; external spool reportedly worked, on an earlier firmware.
- [October 2026 community report](https://www.reddit.com/r/QIDI/comments/1xcugvt/qidi_q2_combo_extruder_jams_and_repeated_wrapping/) describes jams, wrapping warnings, invalid stepper and buffer reset messages, with an external-spool comparison.
- [Issue #32](https://github.com/QIDITECH/QIDI_Q2/issues/32) concerns a different Box runout/toolchange failure.
These reports are not vendor confirmation of a shared root cause.

## Read-only monitoring

The operator started a supervised Benchy comparison with the lid removed on 19 December, using a local polling script. Results pending. [monitor_box.py](../tools/monitor_box.py) provides the same read-only API fields at a two-second interval (slot2; select the matching physical slot for other tests). It uses localhost Moonraker and writes only JSON lines to stdout; no G-code, motion or writes to printer settings. The packaged script was syntax-checked, not separately run on the printer. For standalone execution with Python 3.9+ on the printer, review the script offline and copy only this unprivileged monitor to a private location. Run it on the printer with:

```sh
python3 -u monitor_box.py --slot 2 | tee "/tmp/q2-f19-$(date +%Y%m%d-%H%M%S).jsonl"
```

Stop with Ctrl+C. Keep the captured logs private and inspect/redact before sharing. API status and commanded extrusion velocity are not measured filament motion. A missing field or error is not proof of a fault. Avoid polling at high rates on the resource-limited host.

First clear the obstruction using the normal supported process, confirm extrusion and fan function and supervise any normal print. Stop at loss of extrusion; do not intentionally jam, obstruct sensors or force wrapping errors. Compare external spool versus Box with the same material and print profile, adequate ventilation (lid removed), comparable thermal conditions and same print geometry; change only the feed path between the comparison runs. A successful short print does not exclude long-duration faults.

No F19 firmware change has been proposed or installed.
