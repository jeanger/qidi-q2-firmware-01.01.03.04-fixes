# q2-state — experimental QIDI Box state consistency analysis

An original, standalone Rust analyzer for the Q2 firmware investigation.
It consumes snapshots, not commands. It does not connect to a printer,
replace any host module, write printer settings, move the filament, alter a
sensor, or propose a correction value.

## Reference profile and inputs

The initial profile covers the audited, modified Q2 with one V1 USB QIDI Box,
SoC 01.01.03.04 (NA), Box application 02.03.01.13. The operator must explicitly
select `--v1-single-box`; the program cannot authenticate that hardware or
firmware version. It requires the cached values to indicate one enabled Box.
Other firmware, multi-Box, RS485 and external-spool workflows have not been
validated.

Read newline-delimited complete status queries (JSONL) from a file or stdin:

- Full Moonraker HTTP response: `result.status`, with optional
  `result.eventtime`.
- Existing [monitor_box.py](../../tools/monitor_box.py) output:
  `status`, with its selected fields under `status.saved`.
  This older monitor does not query the controller's nested `box` field or
  Klipper readiness, so some checks will be unavailable. Its null saved
  fields are ambiguous (missing vs explicit None) and are treated as unknown.

Do not feed partial WebSocket notifications as full observations. The analyzer
does not merge partial samples. The saved-variable interface is Klipper's
**cached dictionary**, not a read of the on-disk variables file. It cannot
establish disk/cache divergence or transaction isolation.

## Interpretation

| Report | Evidence needed | Limitations |
|---|---|---|
| Invalid marker | Explicit value outside the reference slot domain | Includes the empty string implicated in the secondary F22 shutdown; not proof that a particular failing path is reachable. Missing data is distinct. |
| Loaded-slot views differ | Both loaded-slot views valid, controller task/operation markers quiescent | Logical views, not physical measurements. |
| Last-load views differ | Both representations valid, same logical field, quiescent controller | Cached variable vs live status, not file contents. |
| Printing synchronization candidate | Quiescent Box task, positive commanded extrusion, assigned Box slot, different known sync marker | Commands are not measured movement. |
| Printing sensor candidate | Positive commanded extrusion in the above context; clear hub or enabled extruder-presence switch reports absent | A switch measures only one position, not extrusion at the nozzle. |
| Retained unload context | Inactive/paused print, a recognized unload retry prefix, no-sync marker present, matching retained Box slot and occupied hub indication | Fits selected F22 evidence; neither proves hub obstruction nor defective sensor. |

The reference hub **API** reports 0 for filament indicated and 1 for empty
indicated. Error-time text-log polarity differs; do not input raw text-log
values. Slot16 and slot-1 are distinct reference sentinels. An empty string
is neither. All results are candidates/observations, not confirmed faults.

A quiescent task requires explicit inactive operation flags, no toolchange,
null flow ID, empty queue, empty current step and no paused task. Missing
or noncanonical flags suppress those comparisons. The checks deliberately
compare only matching logical fields; last loaded and currently loaded need
not be equal. The snapshot is not a synchronized view of all hardware.

A finding has a counter by code and evidence. Three consecutive matching
observations mark it as repeated, not confirmed; this is a sample count, not
a time duration. Capture errors, missing scope, malformed records, duplicate
eventtime, clock rollback and different evidence reset the relevant streak.
Legacy logs may lack eventtime, so duplicate capture records cannot always
be identified. A sample with no findings is not a health certification.

The RE-051 internal exception needs original-host lifecycle testing, not just
a status snapshot. The analyzer does not claim to detect or correct it.
Likewise, it cannot establish F19 filament travel, F22 electrical behavior,
physical safety, or a repair.

## Build and run offline

Rust 1.85.1, Linux. Dependencies are locked in Cargo.lock; serde_json parses
JSON. Fetch the locked dependencies on a development computer (not the Q2):

```sh
cd experimental/q2-state
cargo +1.85.1 fetch --locked
cargo +1.85.1 test --locked --offline
cargo +1.85.1 clippy --locked --offline --all-targets -- -D warnings
cargo +1.85.1 run --locked --offline -- --v1-single-box fixtures/synthetic-trace.jsonl
```

The included fixture is **synthetic**, informed by the public reference
state model, not a printer log. Rows 2–4 demonstrate a repeating sync
candidate, row 5 a toolchange, row 6 a new streak, row 7 a capture gap, row 8
a retained unload context. Output is selected, sanitized JSONL, with input
line numbers and optional eventtime. Input records are limited to 256 KiB
including their newline; oversized lines stop the analysis. Malformed JSON
returns exit code 2 after processing other records. A capture gap or finding
is not itself a CLI failure. Do not share unsanitized source logs.

For an existing private monitor capture:

```sh
cargo +1.85.1 run --locked --offline -- --v1-single-box /path/to/private.jsonl
```

If a new observation is independently needed, the reference host's existing
authorized localhost API can supply a single complete snapshot:
```sh
curl -fsS --max-time 5 'http://127.0.0.1:7125/printer/objects/query?webhooks=state&print_stats=state&box_extras=loaded_slot,last_load_slot,is_tool_change&multi_color_controller=operation,task,box&motion_report=live_extruder_velocity&filament_switch_sensor%20filament_switch_sensor=enabled,filament_detected&save_variables=variables'
printf '\n'
```
Keep this output private and analyze on the development computer. Field
availability depends on the reference configuration; no live query was
performed during development of this tool. Do not generate motions, sensor
faults or power interruptions to collect test data.

## Validation

16 Rust unit/fixture tests passed on x86-64 Linux. Clippy passed with warnings
denied. A static AArch64 Linux musl cross-build using Rust's bundled LLD
succeeded. On 27 December 2026 the operator repeated these checks and ran
the static binary in the existing Debian 11 ARM64 guest under QEMU, replaying
the public eight-row synthetic fixture with the expected observations. See the
[ARM64 validation checkpoint](../arm64-validation-2026-12-27.md). Real status
capture replay and physical printer execution remain unvalidated. No binary is
distributed. Build commands are the same as for
[q2-observe](../q2-observe/README.md), substituting this crate and binary name.
Third-party dependencies have their own licensing; see Cargo.lock and their
upstream license notices. The original source is MIT licensed.

## Related research

- [V1 state model and polarity](../../docs/qidibox/v1-state-model.md)
- [F12 persistence and concurrency](../../docs/qidibox/persistence-and-concurrency.md)
- [F19 silent feed loss](../../docs/19-box-sync.md)
- [F22 unload state model](../../docs/qidibox/f22-unload-state-machine.md)
- [RE-051 lifecycle research](../../docs/qidibox/re051-auto-reload-tool-change.md)

Further work: a separately reviewed read-only collector and timestamped
correlation with q2-observe metadata, then model-based original-host
replay. A replacement writer or controller requires additional evidence and
is outside this tool's scope.
