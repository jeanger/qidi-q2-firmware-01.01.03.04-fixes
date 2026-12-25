# F20 — Reduced startup purge (v0.1.1)

**Classification:** optional material-saving experiment, not a confirmed firmware defect.
**Status:** work in progress / investigation. Offline generator and synthetic tests only; not installed or tested on the audit printer.

## Read-only evidence — 19 December 2026

On the audited QIDI Q2 with QIDI Box and firmware 01.01.03.04, the operator reported this installed macro SHA-256:

`9561860cb2833583f2bb945d2fbee57bf9bf1e4baa1cd5df45dc259020c3936c`

This corresponds to the F04-containing baseline with F15, L01 0.1.2 and F18. The reported macro excerpt for `CLEAR_NOZZLE` commands 5 mm of forward extrusion, resets E, commands another 80 mm, resets E and retracts 2 mm. These are commanded filament lengths, not measured waste. The normal `PRINT_START` calls `CLEAR_NOZZLE`; two other call sites were found in the macro file, as well as a separate `CLEAR_NOZZLE_PLR` definition.

`EXTRUSION_AND_FLUSH` is called separately in the Box-enabled print-start path. No definition was found in the searched CFG files or the configuration object returned by Moonraker. A case-insensitive string search matched `klippy/extras/multi_color_controller.so`. This suggests a compiled implementation but does not establish its registration, behavior or extrusion amount. No binary modification is proposed.

## Candidate

Change only two lines: the long extrusion in `CLEAR_NOZZLE` becomes conditional on an explicit `REDUCED_PURGE=1` parameter, and only the normal `PRINT_START` call passes it. Without the parameter (or with a different value) the original 80 mm command is retained.

| Path | Original commanded forward extrusion | Candidate |
|---|---:|---:|
| Normal print start, CLEAR_NOZZLE | 85 mm | 45 mm |
| Other calls to CLEAR_NOZZLE without the new parameter | 85 mm | 85 mm |
| CLEAR_NOZZLE_PLR, Box flush and other filament-change logic | Unchanged | Unchanged |

The proposed reduction is 40 mm (about 47% of this routine's forward extrusion), equivalent to eight nominal seconds at F300 (5 mm/s); neither total startup time nor waste reduction has been measured. No movement, feed rate, temperature, sensor protection, cutter, wiping, homing, adaptive mesh, extrusion mode or Box command is intentionally changed. The reduced amount applies at normal print start with or without a Box; no same-material detection is attempted. The parameter is deliberate opt-in at that call site, not a claim that every start needs less purge.

Less purge may leave residual material, incomplete priming or inadequate nozzle cleaning before probing, especially after material or color changes. F19 remains a separate investigation; this is not a remedy for extrusion loss. The 40 mm value is an experimental choice, not a calibrated minimum.

## Offline preview only

On the audited printer, the v0.1.0 preview passed the idle/cold check but refused mixed line endings before checking the input digest. No active configuration change was made. v0.1.1 preserves per-line endings; the exact input digest and two-line edit requirements remain unchanged. The revised generator has synthetic mixed-ending coverage; real-file preview remains pending.

On a local test computer, privately copy the exact installed `gcode_macro.cfg` from `/home/qidi/printer_data/config/klipper-macros-qd/`. Keep its original bytes, ownership and mode recorded; do not upload the file or a backup to GitHub. From the repository checkout:

```sh
python3 tools/prepare_patch.py reduced-startup-purge ./gcode_macro.cfg
python3 tools/prepare_patch.py reduced-startup-purge ./gcode_macro.cfg --output ./gcode_macro.cfg.f20
bash tools/check_repo.sh
```

The generator requires the full input SHA-256 above and exact anchors within the two named macro sections. It prints the diff and calculated input/output SHA-256, preserves each original LF or CRLF line ending, including mixed files and writes only a new output file on request. The output digest for the real baseline has not been independently computed in this repository because the full private input was not available. No other baseline is supported. Do not edit the digest to bypass rejection. The synthetic tests exercise scoped changes, rejection and Jinja rendering, not the actual complete private file or QIDI runtime.

There is no automatic installer and no recommendation for general deployment. Before any separately approved device trial, follow [AGENTS.md](../AGENTS.md): verify exact inputs, review the two-line diff, confirm exclusive cold/idle readiness and verified private off-device backup, preserve ownership/mode, then restart Klipper only while cold and idle. Verify ready status before any separately approved supervised print. Compare normal starts with the same material/slot, temperatures and slicer profile; observe waste, cleaning, probing and first-layer extrusion. Stop on abnormal cleaning, extrusion, probing or motion; restore the original rather than reducing further. Do not provoke jams or run hazardous tests.

Rollback is restoration of the verified pre-F20 macro file (the hash above), with ownership/mode preserved and a cold/idle restart. Verify the restored hash and readiness. Roll back F20 first before using F04/F15, L01 or F18 tools; their accepted macro hashes do not include F20. No live rollback, Box regression, reboot persistence or print-quality validation has been performed.

## Historical log follow-up — 25 December 2026

The later private device-data analysis reports that all seven jobs with an 80 mm purge segment logged an automatic buffer reset at print start, while none of seven jobs with the 40 mm segment did. The synthetic V1 model reproduced both message sequences. The archive identifies the reduced purge in the configuration history, but does not independently establish installation of this repository's exact F20 generator output or validate its safety or print quality. No causal link to the later F19 extrusion failure was established. See the [research update](reverse-engineering/research-update-2026-12-25.md).

## Related community approaches

- [Catsarecool700: optimized start macro](https://github.com/Catsarecool700/QIDI-Q2-optimised-start-macro) changes the start sequence more broadly, including cutter and homing calls.
- [MakomiBB: conditional purging and wiping](https://github.com/MakomiBB/Scrubaxi-Automated-Z-Axis-Lead-Screw-Cleaner-for-Qidi-Q2/blob/main/content/conditional_purging_and_wiping/README.md) separates purge and wipe stages; this is a different approach with additional motion/cleaning changes.
- [pavver: QIDI Q2 configuration](https://github.com/pavver/qidi-q2-klipper-config) documents a 01.01.03.04 stock copy and skips chute purge for single-spool printing without a Box, retaining stock behavior with a Box. Its README reports testing without a Box.

These references motivated the investigation. No third-party macro set or proprietary module is redistributed; the candidate is a minimal local transformation of the operator's own file.
