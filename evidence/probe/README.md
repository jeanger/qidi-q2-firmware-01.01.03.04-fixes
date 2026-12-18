# F13 — Normal probing after installation

18 December 2026. One QIDI Q2 with QIDI Box on the audited 01.01.03.04 NA package. See [F13](../../patches/probe/README.md) for scope, module hashes and the offline tests.

After service restart and normal homing, PROBE at X=135, Y=135 mm returned two samples (0.006250 and -0.005937 mm) and reported a result of 0.000156 mm. No retry was reported. PROBE_ACCURACY SAMPLES=20 subsequently sampled the same point at 5 mm/s, with 3 mm retract distance and lift speed 5 mm/s.

[2026-12-18-probe-accuracy.csv](2026-12-18-probe-accuracy.csv) is a transcription of the 20 displayed Z values in acquisition order, not a raw sensor capture. Klipper reported the following statistics (the CSV values are rounded to six decimal places).

| Statistic | Reported value (mm) |
|---|---:|
| Maximum | -0.002812 |
| Minimum | -0.014062 |
| Range | 0.011250 |
| Average | -0.010836 |
| Median | -0.011875 |
| Standard deviation | 0.002498 |

The range is 11.25 micrometres and the reported standard deviation is about 2.50 micrometres. The values trend downward initially; the cause is unknown. This is a single-point repeatability measurement, not an absolute accuracy test, a comparison with the stock code or proof of the retry correction on hardware. No tolerance violation was deliberately introduced. No isolated full post-F13 mesh validation is recorded. A subsequent cube completed according to the operator, with poorer subjective appearance; see the [F08 follow-up](../../docs/08-m204.md#follow-up-print-observation).
