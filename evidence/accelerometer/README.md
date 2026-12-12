# Original accelerometer evidence

Four original CSV files recorded on 11 December 2026 on the audited QIDI Q2. The files are unchanged from the supplied originals; all four Git blob identities matched the local files. SHA-256 checksums are listed in SHA256SUMS.

| File | Condition |
|---|---|
| [lis2dw-20261211_221853.csv](lis2dw-20261211_221853.csv) | Original THR firmware |
| [lis2dw-20261211_230013.csv](lis2dw-20261211_230013.csv) | Patched THR firmware |
| [calibration_data_x_20261211_230157.csv](calibration_data_x_20261211_230157.csv) | Post-patch X-axis resonance calibration |
| [calibration_data_y_20261211_230157.csv](calibration_data_y_20261211_230157.csv) | Post-patch Y-axis resonance calibration |

## Recomputed results

| Metric | Original | Patched |
|---|---:|---:|
| Samples | 1984 | 8349 |
| Elapsed time (s) | 5.096612 | 5.222892 |
| Effective rate (Hz) | 389.0820 | 1598.3482 |
| Minimum sample interval (ms) | 2.503 | 0.625 |
| Median interval (ms) | 2.543 | 0.626 |
| Maximum interval (ms) | 3.142 | 0.627 |
| Population SD of intervals (µs) | 104.947 | 0.494 |
| Nonpositive intervals | 0 | 0 |

Effective rate = (N - 1) / (last timestamp - first timestamp). The timestamps are those exported by Klipper, not independent measurements of sensor-clock jitter. There is one stationary recording per condition. This is not a statistical population study or a controlled print-quality benchmark.

The post-patch calibration spectra have 145 frequency bins each. Maximum combined PSD occurs at 51.5 Hz (X excitation) and 48.4 Hz (Y excitation); maximum driven-axis PSD occurs at 51.5 Hz and 50.0 Hz respectively. These peaks are not the same quantity as the recommended input-shaper frequencies. No pre-patch calibration spectrum is included, so spectral changes cannot be quantified from these files.

## Reproduce

From the repository root, run `python3 tools/analyze_accelerometer.py`. Add `--plots DIRECTORY` to generate SVG charts with matplotlib installed. To verify original files, run `sha256sum -c SHA256SUMS` from this evidence directory. The script also verifies the SHA-256 manifest before analysis.

No serial numbers or device identifiers are present in the CSV headers or numeric rows. Filenames retain original recording dates and times. Full firmware read-back reports are not included.
