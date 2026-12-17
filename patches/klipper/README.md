# Optional local includes for the audited Q2

These snippets target the [observed 01.01.03.04 NA build with Box](../../docs/baseline.md).
They leave the vendor macro file in place. Consider each row separately.

| File | When to consider it |
|---|---|
| [q2_m204.cfg](q2_m204.cfg) | [F08](../../docs/08-m204.md) if the local QIDI macro can use an undefined variable. Accepts lone P or T. |
| [q2_temperatures.cfg](q2_temperatures.cfg) | [F09](../../docs/09-electronics.md) for host and THR monitoring. Start with the host block alone. The mainboard MCU sensor caused a connection failure and is excluded. |
| [q2_accel_6000.cfg](q2_accel_6000.cfg) | Optional lower maximum for a supervised comparison **after** verifying F08. Skip if your configured maximum is already 6000 or lower or your calibration does not support the trial. |

## Review before changing a printer

1. Follow the [safety and backup procedure](../../AGENTS.md). Compare firmware on
   the display, staged manifest, running MCU identities and current files.
   Save the whole config with permissions and calibration data off-device,
   verify checksums and confirm that SSH recovery works without Klipper.
2. Check include order and existing definitions, including wildcard matches.
   For F08 confirm QIDI's `[gcode_macro M204]`, `rename_existing: M99204`,
   its two `SET_VELOCITY_LIMIT` calls and support for `ACCEL_TO_DECEL`.
   Stop on a conflicting override, different firmware logic or unknown limits.
   For F09 check the Linux zone, Klipper read access and the exact THR name.
3. Before each edit or restart, keep the machine supervised, cold, stationary
   and idle with all heater targets zero, no paused job and no pending settings.
   Prevent remote starts. Run the reviewed [idle check](../../tools/check_idle.py)
   on the printer. Recheck if the state changes. Never edit during a print.

## Apply one reviewed change at a time

Work on a copy first. Place only the selected file next to the active
`printer.cfg`, outside the vendor macro wildcard. Preserve owner and mode.
For the first sensor check use only the Host_CPU section. Back up that
working file before adding the Toolhead_MCU section in a separate step.
Review the diff, including the absence of changes to the calibration block.

Add **one selected line** from the following examples at the end of the
ordinary configuration. On the audit printer this was after
`[ai_func_manager]` and before the generated `#*# ... SAVE_CONFIG` marker.
The examples are commented. Remove the leading comment on the selected line
in the editor. These lines belong in the config file, never in the shell.

```ini
# [include q2_m204.cfg]
# [include q2_temperatures.cfg]
# [include q2_accel_6000.cfg]
```

With the operator's approval, issue `RESTART` in Fluidd, then `STATUS`.
Wait for `Ready`. No `SAVE_CONFIG` is needed. Stop on errors or implausible
readings. For F08 query `SET_VELOCITY_LIMIT` without arguments before and
after each test. A bare `M204` should leave acceleration unchanged.
Use the [recorded inputs and results](../../docs/08-m204.md) as a reference
for the matching configuration. Runtime tests change acceleration even
without movement. Restore the verified starting value before printing.
For F09 [check readings](../../docs/09-electronics.md) after each stage.

## Rollback

With the printer secured and inactive, restore the previous file or remove
only the new include, preserving all other local changes. Remove the 6000
trial before removing its M204 dependency. If Klipper cannot connect, keep
the machine out of service and use the verified SSH backup to undo the last
edit. After review, restart once and verify readiness, prior limits and
working temperature readings. Stop if recovery fails. Re-evaluate the
local includes after any firmware update.

## Offline checks

Run `bash tools/check_repo.sh` on a PC. Python 3.9+ with Jinja2 is needed
for the macro rendering test. Without Jinja2 it is reported as skipped.
The checks parse snippets and render the macro with synthetic parameters.
They do not emulate the printer's G-code parser or MCU firmware.
