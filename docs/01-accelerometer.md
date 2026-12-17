# F01 — LIS2DW toolhead sampling defect

Target THR 02.02.01.08, SoC 01.01.03.04. A stationary capture returned approximately 389 samples/s despite the configured 1600 Hz. The known upstream FIFO-empty logic error is consistent with the affected binary and community patch.

- Upstream: https://github.com/Klipper3d/klipper/commit/6269dda56bb7c08263153b18715d08e2d964bcab
- QIDI issue: https://github.com/QIDITECH/QIDI_Q2/issues/39
- Community patch: https://github.com/rayaanatif/qidi-q2-accelerometer-fix

The upstream correction, authored by Kevin O'Connor, tests whether the FIFO count is zero instead of using a nonzero count as the empty condition. QIDI issue #39 independently documents the defect on earlier packages using this toolhead version. The local binary patch and flashing procedure use existing community work; this project does not claim authorship. Existing community tooling was used to back up the application, probe without erase, transfer the patched application and read back the application and unchanged bootloader.

| Measurement | Original | Patched |
|---|---:|---:|
| Samples | 1984 | 8349 |
| Duration (rounded) | 5.097 s | 5.223 s |
| Observed rate | 389.08 Hz | 1598.35 Hz |

Recorded SHA-256 values (not recomputed here):

- Original application: `1d34b4b0142f2a2047f08c2fae59d827bcee0adbd1563b4bd1de311dff8b2d62`
- Patched application: `9d2360ba47ebd720dbef07a0a4ebaf26004360bca090997d7b4a118c41460ac9`
- Bootloader before/after: `31f8344db7b091df5429960bc9cd06065e2188c3b8092e43fb65eb3f2833723c`

SHAPER_CALIBRATE completed on both axes. Original X/Y: 3hump_ei 68.8 Hz / mzv 42.2 Hz. New X/Y: 3hump_ei 94.4 Hz / mzv 50.8 Hz. Suggested acceleration ceilings: 6400 / 7600 mm/s²; motion limits were unchanged during F01. A later [F08 trial](08-m204.md) separately reduced the configured maximum. These are printer-specific model-fit results, not proof of changed mechanical resonances.

The original CSV captures and both post-patch calibration spectra are now published in [accelerometer evidence](../evidence/accelerometer/README.md), with SHA-256 checksums and a reproducible analysis script. The original measurements were independently recomputed as (N-1)/elapsed time and confirm the rates above. Full firmware read-back reports remain unavailable. No firmware binaries or automatic flasher are distributed. The [recorded flash procedure](../patches/toolhead/README.md) documents the exact local commands, tool identities, compatibility checks and read-back outcome; it is not a newly validated installer. A matching version string alone is not sufficient to authorize a binary patch.
