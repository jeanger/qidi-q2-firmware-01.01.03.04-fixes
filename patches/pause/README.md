# F18 — Correct the Box stepper name in PAUSE

On 18 December 2026, a print on the audited Q2 paused with a wrapping-filament alert (QDE_004_013). Klipper also reported an invalid stepper name, "box_stepper slot2". The command handler indexes its enabled-stepper map by motor name, while Moonraker exposes Box status objects with a different name. The observed motor names are slot0 through slot3; the saved slot_sync value was 'slot2' (physical slot 3).

The PAUSE macro correctly looks up the status object but mistakenly passes that object's name to SET_STEPPER_ENABLE. [F18.patch](F18.patch) removes only the prefix in the command argument. The status-object check and the original disable operation remain unchanged. No sensor, heating, motion or error detection logic is bypassed. The invalid name is a confirmed defect; whether it contributes to any actual jam is unknown. See the separate [F19 investigation](../../docs/19-box-sync.md).

## Exact compatibility

Target file: /home/qidi/printer_data/config/klipper-macros-qd/gcode_macro.cfg.

F18 does not depend on F15 or L01, but all four supported macro baselines contain F04. Its single PAUSE line is identical in all four published macro baselines below, and the patch hunk (lines 591–597) does not overlap the F15 lines (63, 274, 528) or the L01 `SMART_STATUS` string. Accept only these exact input hashes; refuse any other input, even on the same firmware version.

| Input baseline | Input SHA-256 | Patched SHA-256 |
|---|---|---|
| Audited base (contains F04) | `26e1971889b196095137bf2a30a7c4887c26c877cc32aa5e6465186805253314` | derived by the runner (not yet recorded) |
| F15 (contains F04) | `c3a70d58daab8a4eccf7bdd329a7b090d87c3dc16e344da7b0d78e25da12875c` | derived by the runner (not yet recorded) |
| Audited base (contains F04) + L01 0.1.2 | `8c0fdcdbe43066175cb15a377a89979e4e078533f5cad0f117bef102025ec53d` | derived by the runner (not yet recorded) |
| F15 + L01 0.1.2 (contains F04) | `5404de269649eabf07d8cc85a0c1aede9651171a327d1b9d713ee6479be23219` | `9561860cb2833583f2bb945d2fbee57bf9bf1e4baa1cd5df45dc259020c3936c` (recorded) |

F18.patch: `07c32934c0d7b596092f54c6601d4d5db0906bb3c690012d3d52e635faa20529`.

The macro hash `26e19…`, previously labelled "original" or "OEM", is not the vendor macro: it already contains the [F04](../../docs/04-adaptive-mesh.md) adaptive-mesh change. A read-only device check on 19 December 2026 found `ADAPTIVE=1` in G29 of the installed macro with hash `9561860…`; F15, L01 and F18 do not change G29, so every baseline in this table contains F04. A true vendor macro has a different, unpublished hash and is refused.

Only the F15 + L01 result was recorded from an actual preparation. The repository does not contain the private macro files, so the other three patched hashes cannot be published here. The runner derives them and anchors each one to the recorded value: it applies the hash-verified F15 macro hunks and the L01 macro rule to the input and to the F18 result. They must reproduce `5404de…` and `9561860…` exactly. Record the printed patched hash for your baseline before installation.

## Supported order and rollback

The macro changes form a stack. Remove them in reverse order of installation; F18 is always the outermost macro change.

1. Optional F15, then optional L01 0.1.2, then F18. F15 and L01 refuse a macro that already contains F18. To add them later, roll back F18 first, then reapply F18 to the new baseline (its patched hash changes).
2. Roll back F18 by restoring its exact verified pre-change backup. This must happen before rolling back L01 or F15. The L01 helper refuses a macro with F18, so it cannot overwrite the correction.
3. L02 does not change the macro. L02 0.2.1 recognizes F18 for `check` and `rollback` only, by reverting exactly the F18 hunk and requiring a known L01 macro hash. L02 can therefore be rolled back, and F13 after it, while F18 stays installed. L02 `apply` and `dry-run` refuse a macro with F18: apply L02 before F18, or roll back F18 first.

## Offline review

On an offline computer with Python 3.9+, Jinja2 and GNU patch, use a private copy of the exact source:

```sh
python3 -I -B patches/pause/test_offline.py /path/to/private/gcode_macro.cfg
```

The runner verifies the hashes of F18.patch, F15.patch and the L01 0.1.2 helper, then the input hash. It applies the public patch to a temporary copy and checks that only the single PAUSE line changed (all other bytes, including mixed line endings, are preserved). It then checks the reverse patch and the F15 + L01 anchor described above. Finally it renders the PAUSE macro for four slots with wipe off/on, an already-paused state, missing slot, absent slot16 and no-Box mock, and parses the rendered command the way Klipper does (`shlex`) to confirm the stepper name `slotN`. The F15 + L01 baseline passed the earlier version of these checks on 18 December (repeated with the public patch on 19 December). The other three baselines have been tested only with synthetic public fixtures (`tests/test_f18_decoupling.py`); no private copy of them was available to this revision. Missing-object behavior is synthetic, not a live Klipper test.

To prepare a review copy, verify the input hash first, copy it into a new private directory and apply with GNU patch --binary --batch --forward --fuzz=0 -p1 against that directory. Compare the patched SHA-256 with the value printed by the runner for the same input, and inspect the diff. Follow [shared maintenance instructions](../README.md) and [AGENTS.md](../../AGENTS.md): physically supervised cold/idle printer, all targets zero, no active/paused print, exclusive access, private off-device backup and verified restore route, stopped Klipper for replacement, original ownership and mode preserved. Recheck readiness after restart. Never deliberately cause a filament jam or force a pause fault to test this patch. Restore the exact input macro from the verified backup to roll back.

## Device status

The operator confirmed F18 was installed and a later print started. That print developed loss of extrusion without an automatic pause and was manually cancelled. The F18 corrected pause path has not yet been verified on hardware, and no causal relationship to the new failure has been established. Do not present F18 as a fix for wrapping alerts or silent extrusion loss.

Only a minimal macro diff and original test code are distributed. Vendor material retains applicable terms; see [LICENSING.md](../../LICENSING.md). No complete macro or private backup is distributed.
