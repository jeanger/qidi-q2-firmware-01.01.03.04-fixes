# F04 — Native adaptive bed mesh

The vendor KAMP wrapper enforces a large minimum X range and full Y travel; minimum grid on the inspected configuration was 4×6. The existing fork supports native adaptive mesh via the renamed command _BED_MESH_CALIBRATE.

The local G29 adaptive branch replaces BED_MESH_CALIBRATE PROFILE=kamp with:

```gcode
_BED_MESH_CALIBRATE PROFILE=kamp ADAPTIVE=1 ADAPTIVE_MARGIN=10
BED_MESH_PROFILE SAVE=kamp
```

Explicit save is necessary for the vendor persisted profile handling. Existing SAVE_CONFIG_QD and saved profile variable handling were retained; nonadaptive branch and mechanical limits unchanged.

| Test | X range | Y range | Grid | Span |
|---|---|---|---|---:|
| Small cube | 115–155 mm | 115–155 mm | 3×3 | 0.083594 mm |
| Cold-boot Voron Cube | 110–160 mm | 110–160 mm | 3×3 | 0.099141 mm |

Both prints completed and nine points persisted. 62.5% fewer points than vendor minimum, not a measured startup-time reduction. Profiles do not establish whole-bed flatness. Test multiple objects, edge objects, no-object fallback, purge behavior and power-loss recovery before adoption. Restore original macro for rollback.

Related: https://github.com/QIDITECH/QIDI_Q2/issues/42
