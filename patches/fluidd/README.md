# F17 — restore QIDI Box visibility in Fluidd (preview 0.5.3)

Target: the audited Q2 SoC package 01.01.03.04 NA with the original Fluidd bundle `index-nyEzQB9T.js`. This is a separate, experimental add-on, not an official Fluidd release. The original bundle and vendor material table are not distributed or replaced.

## Screenshot

![QIDI Q2 Fluidd dashboard with F17 Box card, four slots, external spool and native Load/Unload operation status](dashboard-0.5.2.webp)

*Live screenshot from the tested Q2, 18 December 2026: slot 3 loaded, with the native BOX_WIPE operation still in progress.*

![Close-up of the QIDI Box card after the native operation completed](box-card-0.5.2.webp)

*Detail view: slot 3 loaded, with completion reported by the printer. Physical filament verification is still required.*

## Problem and approach

The bundled dashboard no longer exposes the Box material panel, but the live Vuex printer state still exposes `box_extras`, `multi_color_controller` and per-slot stepper data. The legacy numeric `slots` fields do not describe the selected material reliably; `boxes[].filament_info` and `multi_color_controller.extra.filament_info` expose the resolved material ID, name, vendor and colors. Read the latter. The add-on attaches a native dashboard card alongside Thermals using the existing Vue instance and sends explicitly requested commands through Fluidd's existing sender. Since 0.5.2 it reads full status from Moonraker using the existing same-origin HTTP endpoint; no store writes, new WebSocket, backend daemon or Klipper change.

The approach was motivated by the community [qidi-q2-fluidd-box-fix](https://github.com/Jonathall/qidi-q2-fluidd-box-fix), which modifies a stock bundle. F17 instead implements a separate helper; it does not redistribute that bundle or the community drop-in. Vendor UI/API internals are not a stable public interface.

## Progress on 18–19 December 2026

| Version | Change | Device evidence |
|---|---|---|
| 0.1 | Console-only dashboard placement prototype | Initial anchor failed; placement revised |
| 0.2 | Native card, temperature, humidity, slot material/color, loaded state, external spool | Installed and displayed on one printer |
| 0.3 | RFID action, explicit click and local pending guard | Read operation reported by operator; RFID state observed transitioning 0 → 1 → 0. This does not prove a valid tag was read. Only physical slot 1 carried a tag. |
| 0.4 | Local catalog per nozzle diameter, manufacturer/material/color editor, explicit Save and confirmation from printer state | Four catalog URLs matched original files byte-for-byte; slot 4 color-only command round trip verified via API; installed editor reported working and Odorless ABS restored. External spool write, display synchronization and persistence after reboot not yet established. |
| 0.5.0 | Native Box load/unload, confirmation dialog, operation progress and local pending guard | Offline preview only; initial requirement for enabled filament sensor would block loading on stock idle Q2. Not installed. |
| 0.5.1 | Allow raw filament sensor state while automatic events are disabled | Slot 3 Load completed via Fluidd (133 s, native flow success). Unload returned to idle; completion lock required a page reload. |
| 0.5.2 | Full same-origin status query, rather than relying on partial Vuex task notifications | Operator reported successful repeat Load/Unload cycle without reloading. Offline tests replay partial Vuex, status-query failures and incomplete HTTP responses. |
| 0.5.3 | Local API/WebSocket/active-instance binding and connection identity checks | Offline regression passed; installed on 19 December 2026 with verified JS SHA-256 and operator-reported successful initial UI check. QIDI Vuex configuration fields verified read-only in the existing browser. |

Slots 1–4 correspond to command indexes 0–3. The `slot16` sentinel means no Box slot is reported loaded; it does not prove that an external spool is physically loaded. External spool metadata is shown separately; writing that metadata has not been validated on hardware. Input detection combines `box_inserted_N` and `runout_button`; ambiguous signals display unknown. RFID status fields can return to zero even with a tagged spool present. Do not equate idle RFID status with absence of a tag.

The editor reads the four nozzle-specific catalogs from the printer. Manufacturer changes clear the material choice. Only single-color entries and inserted Box slots are editable. A local lock and fresh readiness/idle/Box checks prevent most inadvertent concurrent requests; this is not a hardware interlock or a guarantee against races with other clients. No automatic retry. Confirmation requires matching material ID, name, vendor and color in live data. The firmware remains authoritative. Load/unload now call the original QIDI sequences with explicit operator confirmation. No Eject, drying, direct temperature-setting or independent movement control is provided. Do not test by initiating a print or provoking a fault.

## Native Load / Unload and state handling

The stock touchscreen executable contains the literal prefixes `LOAD_FILAMENT_CONTROL SLOT=`, `UNLOAD_FILAMENT_CONTROL SLOT=` and `EJECT_FILAMENT_CONTROL SLOT=`. Eject remains out of scope, because its behavior has not been characterized. Slot numbering is zero-based in the G-code. For the native touchscreen test with physical slot 4 (command index 3), the observed flows were:

| Operation | Flow ID | Native queue | Time |
|---|---:|---|---:|
| Load | 1 | BOX_HEAT → BOX_LOAD → BOX_WIPE | 149 s |
| Unload | 3 | BOX_HEAT → BOX_CUT → BOX_UNLOAD | 89 s |

The firmware itself selected 280 °C for the physically confirmed Odorless ABS. This is a historical observation, not a recommended temperature. Both loaded-slot fields changed before the flow ended; the heater target also returned to zero before final idle. Load and Unload must use the native flow, never a hand-written heating/motion sequence.

The tested `filament_switch_sensor.py` updates `filament_present` before checking `sensor_enabled`. Therefore `enabled: false` disables the automatic event actions, not the raw sensor status. v0.5.1 corrected the initial guard without sending a sensor-enable command. Load still requires a known clear switch state and operator confirmation that the physical material, filament path and print area are correct. Unload requires the slot to be reported loaded. Motion actions are restricted to the four slots of the single online first Box. No external spool motion is implemented.

The first Fluidd Load of physical slot 3 started at 22:21:01 and reported “Flow completed successfully” at 22:23:14; Unload later returned to idle. The UI lock did not release until reload. Investigation showed that Vuex could replace the nested task object with just `current_step` or `current_queue` and `current_step`, omitting `flow_id` and `is_paused`. A full same-origin HTTP query returned the actual idle values `flow_id: null`, `is_paused: false`, empty queue and empty step. Treating missing values as idle would have weakened the guard.

v0.5.2 uses a full read of the relevant Moonraker objects every two seconds while the card is mounted or a request is pending, and a fresh read before every action (again after confirmation for Load/Unload). No overlapping background reads or writes to the Vuex store. A failed/incomplete HTTP response blocks controls. A matching native flow must be observed before an idle state with zero heater target and consistent loaded-slot fields can confirm completion. Unknown or interrupted outcomes are reported as uncertain; the six-minute motion timeout keeps the local lock. No automatic retry. Reloading removes local state, not the native operation; inspect the printer locally before reloading after uncertainty. The local guard cannot serialize other clients or replace hardware protections. The operator reported the 0.5.2 Load–Unload cycle working after installation; no detailed second trace was retained.

## Local printer instance binding (0.5.3)

The audited QIDI Fluidd bundle exposes `config.apiUrl`, `config.socketUrl`, `config.instances` and `socket.connectionId` in Vuex. On the existing 0.5.2 installation, a read-only browser inspection showed one active instance, the API matching the dashboard origin, a matching `/websocket` endpoint, a positive numeric connection ID and ready/connected notification state. No private device address or connection ID is retained here.

F17 remains a **local-printer-only** add-on. It requires the absolute API URL to match the browser origin (root path), the configured WebSocket URL to match the same host/port and scheme (HTTP → WS, HTTPS → WSS) at `/websocket`, and exactly one active instance with matching URLs. Missing, inconsistent or unsupported configurations fail closed. It also requires a positive safe-integer connection ID and ready API, WebSocket and Klipper connection state.

The status request captures the connection identity and rejects responses if it changes before acceptance. F17 rechecks before every native command, after the Load/Unload confirmation, and before saving a material draft. A detected connection/instance change during a pending RFID, metadata or motion operation prevents completion confirmation and retains the local lock, including after timeout or reconnection. Check the physical printer locally before reloading. No new socket, store mutation, backend or QIDI motion sequence is introduced.

The guards compare the configured endpoint and reported connection identity; they do not independently authenticate the physical device or inspect the native sender's transport internals. Custom reverse-proxy prefixes, alternate WebSocket paths and remote instances are not supported. The UI guard cannot serialize other clients or replace a hardware interlock. Offline tests exercise invalid endpoints, missing fields, stale clicks, changes during HTTP responses and confirmation, stale material drafts and interrupted RFID/material/motion requests. Live instance-switch handling and post-update native operations remain unverified.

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
| F17 0.4.0 JS (previous commit) | `9e57de48e930291206bfc8a7f7f021c286d954f5f5b67b4f78ca7c811670a36a` |
| F17 0.5.0 JS (offline only) | `25aedeaf7c814095244136da62b5dce83b0c9b8e1c0f2855d6862f15849da74f` |
| F17 0.5.1 JS | `419b5b477c798b8b178c75288330b0d0e48dba4be3bad6d0d2bc3170d8c0beea` |
| [F17 0.5.2 JS (previous commit)](https://github.com/jeanger/qidi-q2-firmware-01.01.03.04-fixes/blob/5b7eafbe0ce4eec9791f32ee025c55ca6edb4ac4/patches/fluidd/q2-box.js) | `760b5edb2dad161c476cec801bbb6982d93098836087bcefb3a8e1803f132a11` |
| [F17 0.5.3 JS](q2-box.js) | `d814e1df0c7f9ce187a535ca43cf7c858a378674bcdb0c28494f084c0e945046` |

Offline, with a private copy of original index.html, run:

```sh
python3 patches/fluidd/prepare_index.py ./index.html ./index.f17.html
node --check patches/fluidd/q2-box.js
node patches/fluidd/test.cjs
```

The generator only inserts a single deferred script tag and refuses mismatched input or an existing output file. The stock HTML is not published. For a browser-only preview, inspect the add-on source, then execute it in the console of the idle printer's Fluidd dashboard. Reloading returns the installed version.

## Permanent installation (manual, after review)

1. Verify actual installed firmware and stock file hashes; stop if unexpected. Back up stock index.html and any previous q2-box.js privately on and off the printer. Preserve owner/mode and record checksums.
2. Stage and verify the prepared index.html and reviewed q2-box.js. In an exclusive cold/idle maintenance window, install JS in `/home/qidi/fluidd/assets/q2-box.js` and replace `/home/qidi/fluidd/index.html` with the prepared HTML using same-filesystem temporary files and atomic renames. Preserve original index permissions. Do not replace the original hashed bundle. For an existing 0.2–0.5.2 installation the loader is already identical; back up and replace only JS, checking the previous hash.
3. For the editor, verify the real files `/home/qidi/QIDI_Client/resource/filament_config/filament-{0.2,0.4,0.6,0.8}.json`. Create a new `/home/qidi/fluidd/assets/q2-filaments` directory and only four individual symlinks to those files (not the whole resource tree); do not overwrite existing files. Check each local HTTP URL `/assets/q2-filaments/filament-0.4.json` etc. with curl and cmp against the source. Same-origin access only; no external catalog service or vendor material file modification.
4. Hard-reload Fluidd. Verify native QIDI Box card plus ordinary dashboard, thermals, connection state and material data. Test explicitly while idle, first on a known inserted spool; compare firmware data and displayed material. Do not assign incorrect materials for subsequent printing. Restore actual material metadata after testing. For Load/Unload, verify the physical material matches its profile, confirm a clear path and print area, and supervise the native operation throughout. Verify the buttons are disabled during the flow and re-enabled only after confirmed completion; never start further commands if status is uncertain.

No service restart was necessary on the audit printer. Firmware updates may overwrite the loader or change Vue internals, command semantics and catalog structure. Reassess, never blindly reapply.

## Rollback

Restore verified original index.html and remove only the added JS and four links/directory if they were created for F17 (do not delete the symlink targets). For 0.5.3 → an earlier F17 version restore the verified previous JS from backup instead; the loader can remain. Hard-reload and verify. Removing F17 does not undo material changes already stored by the printer. Use the vendor interface to restore correct material metadata if necessary.

## Validation limits

Node syntax and mocked Vue/Vuex tests passed, including 0.5.3 instance-binding regressions. On 19 December 2026 the operator replaced only the JS with the version pinned to commit `083fac37eda8f50a5fc6e365627530a78b5ab97a`. The downloaded SHA-256 matched the table above, the installed header reported 0.5.3, and the operator reported the initial UI check successful. A local backup of 0.5.2 was created; off-device backup and live rollback were not verified. Other hardware observations below refer to 0.5.2 or earlier. No post-update native operation or live instance-switch test was recorded. Local testing also used private real QIDI catalog files; the public synthetic fixture is deliberately smaller. No actual browser automation, all firmware variants, multiple Boxes, multicolor editing, interrupted operations, external spool updates or live printing regression are certified. RFID tag decoding is unverified. Basic Load/Unload and the corrected UI lock were reported working on one Q2; repeated-cycle reliability, failed flows, multiple Boxes, concurrent clients, external spool motion and Eject are untested. No post-change print-quality conclusion.
