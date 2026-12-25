# Firmware research update — 25 December 2026

**Documentation only.** This is a sanitized summary of the second and third private research passes for the modified QIDI Q2 with one V1 Box, SoC package 01.01.03.04. It is not a stock-only reproduction, a replacement firmware or a validated repair.

The underlying archive records 44 research findings: 12 classified by the report as confirmed on the device, 13 applicable without a recorded occurrence, 9 conditional, 9 not applicable and 1 withdrawn. These are the report's classifications, not 44 independently confirmed defects. The original host modules were exercised offline against synthetic hardware models; the third pass also examined configuration history, historical logs and MCU images. The original inputs and test runtime are not distributed, and the reported tests have not been independently repeated here.

## QIDI Box: corrected interpretation

| Finding | Revised evidence |
|---|---|
| RE-002 / F22 | Failed unload can retain the saved slot marker. In the offline model, a normal load with the hub reporting empty overwrites the marker; this is not an unconditional permanent deadlock. No recovery procedure is validated on hardware. |
| RE-003 / F22 | **Withdrawn.** In the examined V1 path, the textual error log inverts the hub sensor value relative to the API. Log value 1 and API value 0 both mean filament detected in this context. |
| RE-004 / F22 | The empty-string reset remains withdrawn; an invalid slot lookup was observed on the subsequent load. Offline tests narrow the failure to the path where the hub still reports filament. |
| RE-005 / RE-028 | Compensation can persist or remain unavailable following interrupted sequences in the offline model. Historical logs show a host restart before the silent-loss job, excluding these mechanisms for that particular incident. |
| RE-006 / F19 | Hall/photo values exposed by the V1 compatibility status are placeholders, not measurements. The identified V2 detector does not establish a corresponding V1 detection mechanism. |
| RE-039 / F19 | Offline tests report that a slot-state change can unintentionally affect global feed correction and wrapping detection. This is a candidate explanation, not a confirmed cause of the historical print failure. |
| RE-040 | Offline tests show restoration to 13.8 mm rather than the configured 13.6 mm after compensation on this baseline. Actual feed distance was not measured. |
| RE-041 / F20 | Seven of seven historical jobs with the 80 mm purge segment logged an automatic buffer reset at startup; zero of seven with the 40 mm segment did. The offline model reproduced both sequences. This association does not establish print-quality improvement or an appropriate purge amount for other materials. |
| RE-029 | A missing material identifier in the active filament database can cause a load-command exception in the offline model. This matters when an update replaces a customized database while a previous identifier remains in persistent state. No such database mismatch was found on the examined device. |
| RE-030 | Offline comparison reports that a status field becoming null can be omitted from subscription updates, potentially leaving a stale UI value. Not observed as a live F17 malfunction. |

### F22 trigger

The historical runout counter for the affected slot and the failure log align with the offline model: a filament-end transition was detected during the job that ended in QDE_004_009. The report interprets the retry value 3000 as three unsuccessful attempts of 1000 each. The slot value -2 indicates failed extruder unload in the examined V1 path.

A short filament remnant or a sticking sensor is still possible. The data do not establish that the slot drive physically lost its grip. The symptom is consistent with [QIDI Q2 issue #46](https://github.com/QIDITECH/QIDI_Q2/issues/46), not proof of an identical physical root cause.

### F19 trigger

The remaining candidates are obstruction downstream of the buffer or loss of the expected feed correction. The available history does not distinguish them. Startup buffer-reset messages occur in successful jobs as well and are not evidence of the later extrusion loss. Heater-power history was not a useful discriminator in this dataset.

## Additional host research

RE-027 reports short forced look-ahead flushes following movement starts in an offline comparison with upstream Klipper. No print artifact has been attributed to this behavior on the device. RE-036 identifies candidate upstream fixes in the native helper sources; a backport and validation remain outstanding.

Other findings, including safety-sensitive host and MCU behavior, are retained for private verification and coordinated reporting under [SECURITY.md](../../SECURITY.md). No fault induction on a physical printer is proposed.

## Architecture and references

The report identifies an August 2024 Klipper base (candidate revision `d7d9092a920b`), a V1 host-controlled Box path through a Klipper MCU and an alternative V2 RS-485 path. The audited printer uses V1. Current upstream MCU commands are not automatically compatible with the vendor host.

[Bunny Box](https://github.com/Wazzup77/Bunny-Box) and [Happy Hare](https://github.com/moggieuk/Happy-Hare) were reviewed at revisions `4268cc8` and `b7c0a35` respectively as comparison material only. This project's objective remains selective diagnosis and correction of the original QIDI firmware. Neither project is installed, required or incorporated by this research update.

## Next steps

- Review the original V1 buffer-control behavior and regression cases offline, including load, unload, tool changes and interrupted operations.
- Check material-database consistency and UI subscription semantics without modifying device state.
- Compare upstream motion changes individually; no wholesale firmware migration.
- Keep physical safety concerns private pending appropriate review and vendor coordination.

No source reconstruction, firmware image, raw device log, private backup, executable patch or reset procedure accompanies this update. No device change has been performed for this publication.

See [F19](../19-box-sync.md), [F22](../22-box-unload-recovery.md), [F20](../20-reduced-startup-purge.md), [Box research](../qidibox/README.md) and the [research register](findings.md).
