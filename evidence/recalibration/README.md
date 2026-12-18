# Follow-up resonance investigation — 18 December 2026

One previously modified Q2, corrected THR accelerometer firmware, new cooling duct, F08 acceleration trial, F13 and F15. Diagnostic follow-up to the reported poorer Voron cube. Not a controlled comparison of stock and modified firmware.

## Stationary data

All six raw stationary captures were examined locally; these are derived summaries, not the raw files. Sample rate = (N−1)/(last timestamp−first timestamp). Population standard deviation of each acceleration column in mm/s²; gravity/DC is excluded by the standard deviation. These are not the numbers from Klipper's MEASURE_AXES_NOISE, which averages the PSD bins.

| Capture | Samples | Hz | X std | Y std | Z std |
|---|---:|---:|---:|---:|---:|
| 15:09 | 8021 | 1597.97 | 163.99 | 58.70 | 52.31 |
| 15:13 | 8015 | 1598.08 | 162.47 | 59.22 | 51.77 |
| parallel_test | 9105 | 1598.23 | 39.90 | 43.33 | 42.41 |
| test_a | 8044 | 1598.21 | 40.24 | 44.88 | 42.01 |
| test_b | 9155 | 1598.24 | 40.05 | 44.98 | 42.44 |
| test_c | 8001 | 1598.30 | 39.60 | 44.36 | 42.18 |

Initial console X noise was 36.501096 vs Y 4.360809 and Z 3.535073. Three later runs returned about 1.93–2.01 X, 2.26–2.39 Y and 2.19–2.22 Z. The 15:13 standalone capture still had elevated X variation despite lower nearby console readings. Concurrent and alternating captures subsequently showed low variation; no causal explanation was established. With XYZ homed and steppers energized, three checks returned X 1.69–1.74, Y 1.97–2.06, Z 1.96–2.02. The board fan was previously observed at full speed when the Z steppers were active; the fan is not proven to be the cause.

The sample rate remained near the nominal 1600 Hz throughout. This does not prove that the stationary vibration spectrum is always stable.

## Resonance spectra

The three CSV files in this directory are the original spectra, not raw accelerometer samples; verify with `sha256sum -c SHA256SUMS`. The peak listed below is the maximum directional PSD bin at frequencies ≥10 Hz (not an optimized shaper frequency).

| Spectrum | Axis peak | Peak PSD (CSV units) |
|---|---:|---:|
| X first scan | 51.5 Hz | 1.278e7 |
| X verification | 51.5 Hz | 1.308e7 |
| Y scan | 49.9 Hz | 1.478e7 |

The two X spectra reproduce the dominant frequency and differ by about 2.35% at their peak. The QIDI resonance tester overrides the normal acceleration ceiling during a sweep: configured accel_per_hz was 150, upper default frequency ~133 Hz; the source computes the sweep limit from their product. A normal ceiling of 6000 therefore does not guarantee a 6000 ceiling during calibration. Do not copy or run a sweep blindly. The original 6000 limit was verified restored after testing.

The printer's calibration plotting script lacked matplotlib; no packages were installed on the printer. The QIDI normalization divides PSD by frequency + 0.1 and removes low-frequency bins. Raw spectra and normalized calibration outputs are not interchangeable. The selected settings were trial parameters informed by the repeated scans, not transferable optimal settings.

## Trial and persistence

| Setting | Before | Trial / after restart |
|---|---|---|
| X | 3hump_ei, 94.4 Hz | mzv, 52.8 Hz |
| Y | mzv, 50.8 Hz | mzv, 50.0 Hz |
| damping X/Y | 0.1 / 0.1 | unchanged |
| max_accel | 6000 mm/s² | unchanged |
| max_velocity | 600 mm/s | unchanged |
| minimum_cruise_ratio | 0.5 | unchanged |
| square_corner_velocity | 8 mm/s | unchanged |

The operator used SET_INPUT_SHAPER to apply the trial in memory; no pending save config was present. A private backup of printer.cfg was made, and only the three changed values in the existing auto-generated input_shaper block were changed. After an idle restart, STATUS, SET_INPUT_SHAPER and SET_VELOCITY_LIMIT confirmed the values above. This records the historical action, not a recommendation to manually edit the generated block on other printers.

Three Voron cubes were recovered and photographed: latest trial, earlier same-day pre-MZV cube, Sunday two-tone Sunlu PLA+ cube. The operator described differences as marginal and noted a slight line/groove before and after the recessed logo. Colors/material and lighting differ; no blind or dimensional comparison. No clear quality regression or improvement established. Pressure advance, flow, cooling and speed transitions remain possible contributors. Do not infer the cause from a photo or from the X resonance alone. No live tolerance-retry messages were found in the earlier logs; that does not prove F13 was never executed.

See [F08 follow-up](../../docs/08-m204.md) and [original December 11 measurements](../accelerometer/README.md). Calibration values belong only to this particular machine.
