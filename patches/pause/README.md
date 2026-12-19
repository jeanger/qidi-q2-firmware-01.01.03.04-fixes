# F18 — Correct the Box stepper name in PAUSE

On 18 December 2026, a print on the audited Q2 paused with a wrapping-filament alert (QDE_004_013). Klipper also reported an invalid stepper name, "box_stepper slot2". The command handler indexes its enabled-stepper map by motor name, while Moonraker exposes Box status objects with a different name. The observed motor names are slot0 through slot3; the saved slot_sync value was 'slot2' (physical slot 3).

The PAUSE macro correctly looks up the status object but mistakenly passes that object's name to SET_STEPPER_ENABLE. [F18.patch](F18.patch) removes only the prefix in the command argument. The status-object check and the original disable operation remain unchanged. No sensor, heating, motion or error detection logic is bypassed. The invalid name is a confirmed defect; whether it contributes to any actual jam is unknown. See the separate [F19 investigation](../../docs/19-box-sync.md).

## Exact compatibility

Target file: /home/qidi/printer_data/config/klipper-macros-qd/gcode_macro.cfg.

This is the already-modified local F15/localization macro variant, not a stock firmware hash or a general-purpose installer. Refuse mismatched input, even on the same firmware version. In particular, existing localization rollback helpers may reject the F18 hash; restore F18's exact pre-change backup before removing localization or F15.

| File | SHA-256 |
|---|---|
| Input macro | `5404de269649eabf07d8cc85a0c1aede9651171a327d1b9d713ee6479be23219` |
| F18.patch | `07c32934c0d7b596092f54c6601d4d5db0906bb3c690012d3d52e635faa20529` |
| Patched macro | `9561860cb2833583f2bb945d2fbee57bf9bf1e4baa1cd5df45dc259020c3936c` |

## Offline review

On an offline computer with Python 3, Jinja2 and GNU patch, use a private copy of the exact source:

```sh
python3 -I -B patches/pause/test_offline.py /path/to/private/gcode_macro.cfg
```

The test applies the public patch to a temporary copy, verifies both hashes and every other byte, including mixed line endings, and renders the PAUSE macro for four slots with wipe off/on, an already-paused state, missing slot, absent slot16 and no-Box mock. All these checks passed on 18 December (repeated with the public patch on 19 December). Missing-object behavior is synthetic, not a live Klipper test.

To prepare a review copy, verify the input hash first, copy it into a new private directory and apply with GNU patch --binary --batch --forward --fuzz=0 -p1 against that directory. Verify the patched SHA-256 and inspect the diff. Follow [shared maintenance instructions](../README.md) and [AGENTS.md](../../AGENTS.md): physically supervised cold/idle printer, all targets zero, no active/paused print, exclusive access, private off-device backup and verified restore route, stopped Klipper for replacement, original ownership and mode preserved. Recheck readiness after restart. Never deliberately cause a filament jam or force a pause fault to test this patch. Restore the exact input macro from the verified backup to roll back.

## Device status

The operator confirmed F18 was installed and a later print started. That print developed loss of extrusion without an automatic pause and was manually cancelled. The F18 corrected pause path has not yet been verified on hardware, and no causal relationship to the new failure has been established. Do not present F18 as a fix for wrapping alerts or silent extrusion loss.

Only a minimal macro diff and original test code are distributed. Vendor material retains applicable terms; see [LICENSING.md](../../LICENSING.md). No complete macro or private backup is distributed.
