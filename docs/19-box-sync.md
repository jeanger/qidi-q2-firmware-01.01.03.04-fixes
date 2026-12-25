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

## Comparing the two failed attempts

Moonraker history lists the same job filename for both attempts. The first job paused with a wrapping alert and was later cancelled (542.1 mm reported). The second continued moving without extrusion until manual cancellation (2,398.2 mm reported). The second value includes any commanded feed after flow stopped. Neither the history totals nor SD byte offsets establish the physical length fed before failure. These records cannot test a recurring distance threshold.

Both attempts logged an automatic buffer reset followed by successful initialization during startup. The clean cube below also logged a reset at 01:42:34 and successful initialization at 01:42:51, before both drives were enabled at 01:43:19. The startup message alone does not distinguish success from failure.

## Supervised XYZ calibration cube on 19 December 2026

Moonraker identifies the 01:35 job as `xyzCalibration_cube.gcode.3mf` (1,735.2 mm reported for the whole job).

The operator confirmed a clean, complete print from physical Box slot 3 (`slot2`) with SUNLU High Speed PLA+ and the lid removed. Klipper reported `complete` at 02:06:25. The local monitor captured 641 snapshots from 01:34:56 to 02:07:04, typically three seconds apart (range 2–4 s).

For the comparison we used the 442 samples from 01:43:19 through 02:05:28, starting when both drives were enabled after preparation and ending just before the filament switch was disabled during shutdown.

| Signal | Observed in that window |
|---|---|
| Nozzle | Target 210 °C throughout, measured 208.83–211.41 °C |
| Chamber | 23.04–30.97 °C |
| Hotend fan | 100% command, approximately 15,749–16,072 rpm |
| Feed state | Extruder and slot2 enabled, loaded_slot and saved slot_sync both slot2, load_retry_num zero |
| Filament switch | Enabled and reporting filament present in every sample |

The exposed buffer Hall/photo values stayed zero/false even on this successful run. Their relationship to PB0 remains unverified. Motor enable flags, commanded E motion and a presence switch cannot establish how far the filament actually moved. Short transitions between samples could be missed. This trace covers the successful run only.

The failure did not recur here. The nozzle target and chamber temperature differed from the failed job, and equivalent geometry, duration, retractions and flow demand have not been established. The comparison cannot identify heat creep, exclude an intermittent Box problem or validate F18's PAUSE path. For a more informative comparison, use the original model and matching toolpaths if available, record the feed path, temperatures and layer at any symptom, and follow the supervised comparison below.

## Read-only monitoring

[monitor_box.py](../tools/monitor_box.py) queries the same read-only API fields and sleeps two seconds after each request (slot2; select the matching physical slot for other tests). It uses localhost Moonraker and writes only JSON lines to stdout; no G-code, motion or writes to printer settings. The packaged script was syntax-checked, not separately run on the printer. For standalone execution with Python 3.9+ on the printer, review the script offline and copy only this unprivileged monitor to a private location. Run it on the printer with:

```sh
python3 -u monitor_box.py --slot 2 | tee "/tmp/q2-f19-$(date +%Y%m%d-%H%M%S).jsonl"
```

Stop with Ctrl+C. Keep the captured logs private and inspect/redact before sharing. API status and commanded extrusion velocity are not measured filament motion. A missing field or error is not proof of a fault. Avoid polling at high rates on the resource-limited host.

If an obstruction is present, clear it using the normal supported process, confirm extrusion and fan function and supervise any normal print. Stop at loss of extrusion; do not intentionally jam, obstruct sensors or force wrapping errors. Compare external spool versus Box with the same material and print profile, adequate ventilation (lid removed), comparable thermal conditions and same print geometry; change only the feed path between the comparison runs. A successful short print does not exclude long-duration faults.

## Follow-up static research (24 December 2026)

See [Box buffer control](qidibox/buffer-control.md) for RE-005–007. The report identifies a possible persistent compensation error after interruption and a variant-specific absence of the identified empty-print detector; it also identifies the Hall/photo fields as V1 compatibility placeholders rather than physical readings. Neither mechanism has been independently validated on the printer or proved to cause the original silent loss. The actual PAUSE/RESUME macros, adapter and effective feed scaling still need confirmation. No pause was reported in the silent-loss job, and the successful comparison had different thermal conditions.

## Follow-up — 25 December 2026

The later private research pass exercised the original V1 modules in an isolated synthetic environment and compared historical device logs. See the [research update](reverse-engineering/research-update-2026-12-25.md). The Hall/photo values are reported to be compatibility placeholders; the active V1 adapter was identified. A host restart before the silent-loss job excludes the stale compensation state (RE-005) and earlier aborted unload state (RE-028) for that job. The startup buffer reset correlates with the longer startup purge, not the subsequent extrusion failure. The remaining candidates include loss of Box feed correction (RE-039) or a physical obstruction on the toolhead side of the buffer. The corrected device analysis reports no other slot was touched and no communication retransmission or motion-reserve anomaly during the print; this weakens RE-039 for this incident but does not exclude an input glitch. Toolhead-side obstruction is a leading hypothesis by elimination, not a measured cause. A preceding warmer Box period may be relevant to material softening; this is an uncontrolled association, not a validated temperature-dependent mechanism. No direct observation distinguishes these possibilities.

A separate [MCU research report](mcu/usb-box.md) examines the USB Box application in emulation and reports no actual filament-motion measurement in the studied configuration. It supports the distinction between commanded motion and physical transport but does not establish why the historical failure began. No MCU timing or communication mechanism was established as its cause.

The fourth host pass reports a revised private buffer-control extension and a 25-case offline regression matrix. Those tests are not physical extrusion tests and do not determine the cause of the historical incident. See [extension research](reverse-engineering/phase4-patchability.md). No F19 firmware change has been installed or approved.
