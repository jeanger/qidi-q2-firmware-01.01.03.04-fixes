# F04 — Native adaptive bed mesh

The vendor KAMP wrapper enforces a large minimum X range and full Y travel; minimum grid on the inspected configuration was 4×6. The existing fork supports native adaptive mesh via the renamed command _BED_MESH_CALIBRATE. This is not proof that the vendor's larger area is unnecessary: QIDI issue #42 identifies front-edge purge lines as a likely reason for retaining the full Y range.

The local G29 adaptive branch replaces BED_MESH_CALIBRATE PROFILE=kamp with:

```gcode
_BED_MESH_CALIBRATE PROFILE=kamp ADAPTIVE=1 ADAPTIVE_MARGIN=10
BED_MESH_PROFILE SAVE=kamp
```

Explicit save is necessary for the vendor persisted profile handling. Existing SAVE_CONFIG_QD and saved profile variable handling were retained; nonadaptive branch and mechanical limits unchanged.

On 19 December 2026 the operator reported the installed macro hash `9561860cb2833583f2bb945d2fbee57bf9bf1e4baa1cd5df45dc259020c3936c` and the adaptive calibration command above at line 1042 in G29. F15, L01 and F18 do not change G29; F04 therefore remains present on the audit device and is part of the audited `26e19…` macro baseline and all its documented derivatives. A-03 is resolved as a baseline labelling issue, not a removal of F04.

| Test | X range | Y range | Grid | Span |
|---|---|---|---|---:|
| Small cube | 115–155 mm | 115–155 mm | 3×3 | 0.083594 mm |
| Cold-boot Voron Cube | 110–160 mm | 110–160 mm | 3×3 | 0.099141 mm |

Both prints completed and nine points persisted. 62.5% fewer points than the observed vendor minimum, not a measured startup-time reduction. Profiles do not establish whole-bed flatness. **Experimental:** the operator’s 19 December read-only macro review found no on-bed prime line: WIPE_NOZZLE_DROP moves across X90–115 without extrusion and ends with MOVE_TO_TRASH; priming occurs at the waste chute. Slicer start G-code has not yet been checked, so an on-bed prime line outside the adaptive mesh remains a possible risk on that path. The change does not relocate a slicer purge line. Before use, inspect the complete slicer start G-code, printer macros and object definitions, and retain the vendor mesh path if their compatibility is uncertain. Validate multiple objects, edge objects, no-object fallback, first-layer clearance and power-loss recovery. Do not infer safety from two successful center-bed prints. To roll back F04, first account for later macro changes (F18, L01 and F15 in reverse installation order, including L02 before L01 if installed). Their rollback restores the F04-containing baseline, not the vendor macro. Use a separate verified pre-F04 backup or the exact matching macro from the SoC package; preserve other changes and calibration.

Related: https://github.com/QIDITECH/QIDI_Q2/issues/42
