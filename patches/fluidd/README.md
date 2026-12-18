# F17 — restore QIDI Box visibility in Fluidd (preview 0.4.0)

Target: the audited Q2 SoC package 01.01.03.04 NA with the original Fluidd bundle `index-nyEzQB9T.js`. This is a separate, experimental add-on, not an official Fluidd release. The original bundle and vendor material table are not distributed or replaced.

## Problem and approach

The bundled dashboard no longer exposes the Box material panel, but the live Vuex printer state still exposes `box_extras`, `multi_color_controller` and per-slot stepper data. The legacy numeric `slots` fields do not describe the selected material reliably; `boxes[].filament_info` and `multi_color_controller.extra.filament_info` expose the resolved material ID, name, vendor and colors. Read the latter. The add-on attaches a native dashboard card alongside Thermals using the existing Vue instance and sends explicitly requested commands through Fluidd's existing sender. There is no new WebSocket, backend daemon or Klipper change.

The approach was motivated by the community [qidi-q2-fluidd-box-fix](https://github.com/Jonathall/qidi-q2-fluidd-box-fix), which modifies a stock bundle. F17 instead implements a separate helper; it does not redistribute that bundle or the community drop-in. Vendor UI/API internals are not a stable public interface.

## Progress on 18 December 2026

| Version | Change | Device evidence |
|---|---|---|
| 0.1 | Console-only dashboard placement prototype | Initial anchor failed; placement revised |
| 0.2 | Native card, temperature, humidity, slot material/color, loaded state, external spool | Installed and displayed on one printer |
| 0.3 | RFID action, explicit click and local pending guard | Read operation reported by operator; RFID state observed transitioning 0 → 1 → 0. This does not prove a valid tag was read. Only physical slot 1 carried a tag. |
| 0.4 | Local catalog per nozzle diameter, manufacturer/material/color editor, explicit Save and confirmation from printer state | Four catalog URLs matched original files byte-for-byte; slot 4 color-only command round trip verified via API; installed editor reported working and Odorless ABS restored. External spool write, display synchronization and persistence after reboot not yet established. |

Slots 1–4 correspond to command indexes 0–3. The observed empty/loaded sentinel `slot16` also corresponds to the external spool in the interface; its edit command is still hardware-untested. Input detection combines `box_inserted_N` and `runout_button`; ambiguous signals display unknown. RFID status fields can return to zero even with a tagged spool present. Do not equate idle RFID status with absence of a tag.

The editor reads the four nozzle-specific catalogs from the printer. Manufacturer changes clear the material choice. Only single-color entries and inserted Box slots are editable. A local lock and fresh readiness/idle/Box checks prevent most inadvertent concurrent requests; this is not a hardware interlock or a guarantee against races with other clients. No automatic retry. Confirmation requires matching material ID, name, vendor and color in live data. The firmware remains authoritative. No load/unload/eject, drying, temperature-setting or movement command has been added. Do not test by initiating a print or provoking a fault.

## Compatibility and preparation

Follow [AGENTS.md](../../AGENTS.md) for exclusive access, cold/idle checks, review, separate approval and off-device backup. The following SHA-256 values identify the audited files, not all packages bearing the version number.

| File | Expected SHA-256 |
|---|---|
| Stock `/home/qidi/fluidd/index.html` | `be8f43ba33e387f7b4eb0ca00c9465b793add5207b90cd4a7cf9455a337b6337` |
| Stock `/home/qidi/fluidd/assets/index-nyEzQB9T.js` | `dfd8fe36257c8d2ef76b95943cf338672c6ddebda6e3f79ade3ccfd194b3e7d6` |
| Stock `officiall_filas_list.cfg` (not changed) | `0cd9d86ca5c77db106a15d8188ca5d72e6122644498d4a525384d7cc0747778f` |
| Prepared `index.html` | `6713e5f03136f97106fb8b2faf8ae63a8f5f0573143fbc9749e5a39698c09b5d` |
| F17 0.2.0 JS | `864cbfaedbcd4dd0c4938a2a3eebd15662c4bdb30a23ec09c71b28c7138b8f99` |
| F17 0.3.0 JS | `0875fd228d3e912d186f0a97c74abf4010eaefae1a605a4947b3a2ae0b9a967a` |
| [F17 0.4.0 JS](q2-box.js) | `9e57de48e930291206bfc8a7f7f021c286d954f5f5b67b4f78ca7c811670a36a` |

Offline, with a private copy of original index.html, run:

```sh
python3 patches/fluidd/prepare_index.py ./index.html ./index.f17.html
node --check patches/fluidd/q2-box.js
node patches/fluidd/test.cjs
```

The generator only inserts a single deferred script tag and refuses mismatched input or an existing output file. The stock HTML is not published. For a browser-only preview, inspect the add-on source, then execute it in the console of the idle printer's Fluidd dashboard. Reloading returns the installed version.

## Permanent installation (manual, after review)

1. Verify actual installed firmware and stock file hashes; stop if unexpected. Back up stock index.html and any previous q2-box.js privately on and off the printer. Preserve owner/mode and record checksums.
2. Stage and verify the prepared index.html and reviewed q2-box.js. In an exclusive cold/idle maintenance window, install JS in `/home/qidi/fluidd/assets/q2-box.js` and replace `/home/qidi/fluidd/index.html` with the prepared HTML using same-filesystem temporary files and atomic renames. Preserve original index permissions. Do not replace the original hashed bundle. For an existing 0.2/0.3 installation the loader is already identical; back up and replace only JS, checking the previous hash.
3. For the editor, verify the real files `/home/qidi/QIDI_Client/resource/filament_config/filament-{0.2,0.4,0.6,0.8}.json`. Create a new `/home/qidi/fluidd/assets/q2-filaments` directory and only four individual symlinks to those files (not the whole resource tree); do not overwrite existing files. Check each local HTTP URL `/assets/q2-filaments/filament-0.4.json` etc. with curl and cmp against the source. Same-origin access only; no external catalog service or vendor material file modification.
4. Hard-reload Fluidd. Verify native QIDI Box card plus ordinary dashboard, thermals, connection state and material data. Test explicitly while idle, first on a known inserted spool; compare firmware data and displayed material. Do not assign incorrect materials for subsequent printing. Restore actual material metadata after testing.

No service restart was necessary on the audit printer. Firmware updates may overwrite the loader or change Vue internals, command semantics and catalog structure. Reassess, never blindly reapply.

## Rollback

Restore verified original index.html and remove only the added JS and four links/directory if they were created for F17 (do not delete the symlink targets). For 0.4 → 0.3 restore the previous JS instead; the loader can remain. Hard-reload and verify. Removing F17 does not undo material changes already stored by the printer. Use the vendor interface to restore correct material metadata if necessary.

## Validation limits

Node syntax and mocked Vue/Vuex tests passed. Local testing also used private real QIDI catalog files; the public synthetic fixture is deliberately smaller. No actual browser automation, all firmware variants, multiple Boxes, multicolor editing, interrupted operations, external spool updates or live printing regression are certified. RFID tag decoding is unverified. Load/unload is deferred.
