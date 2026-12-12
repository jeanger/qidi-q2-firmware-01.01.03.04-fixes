# F01 — LIS2DW toolhead sampling defect

Target THR 02.02.01.08, SoC 01.01.03.04. A stationary capture returned approximately 389 samples/s despite the configured 1600 Hz. The known upstream FIFO-empty logic error is consistent with the affected binary and community patch.

- Upstream: https://github.com/Klipper3d/klipper/commit/6269dda
- QIDI issue: https://github.com/QIDITECH/QIDI_Q2/issues/39
- Community patch: https://github.com/rayaanatif/qidi-q2-accelerometer-fix

The upstream correction tests whether the FIFO count is zero instead of using a nonzero count as the empty condition. Existing community tooling was used to back up the application, probe without erase, transfer the patched application and read back the application and unchanged bootloader.

| Measurement | Original | Patched |
|---|---:|---:|
| Samples | 1984 | 8349 |
| Duration (rounded) | 5.097 s | 5.223 s |
| Observed rate | 389.08 Hz | 1598.35 Hz |

Recorded SHA-256 values (not recomputed here):

- Original application: `1d34b4b0142f2a2047f08c2fae59d827bcee0adbd1563b4bd1de311dff8b2d62`
- Patched application: `9d2360ba47ebd720dbef07a0a4ebaf26004360bca090997d7b4a118c41460ac9`
- Bootloader before/after: `31f8344db7b091df5429960bc9cd06065e2188c3b8092e43fb65eb3f2833723c`

SHAPER_CALIBRATE completed on both axes. Original X/Y: 3hump_ei 68.8 Hz / mzv 42.2 Hz. New X/Y: 3hump_ei 94.4 Hz / mzv 50.8 Hz. Suggested acceleration ceilings: 6400 / 7600 mm/s²; existing motion limits unchanged. These are printer-specific model-fit results, not proof of changed mechanical resonances.

Raw capture CSVs and read-back report remain to be added. No firmware binaries or flashing instructions are distributed. A matching version string alone is not sufficient to authorize a binary patch.
