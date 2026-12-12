# Test baseline

11–12 December 2026, one QIDI Q2 with QIDI Box. Stock software progressively modified; not a controlled laboratory A/B test.

| Item | Observed value |
|---|---|
| SoC package | QD_Q2_SOC_01.01.03.04_20261123_Release_NA |
| Linux | Debian 11, kernel 5.10.160, aarch64 |
| SoC | Rockchip RK3308 family, 4 cores |
| RAM | 487 MiB |
| Storage | ~29 GiB eMMC; root ext4 /dev/mmcblk0p6 |
| Main MCU package | 02.01.01.09 |
| Toolhead MCU | 02.02.01.08, running version checked |
| Box package | 02.03.01.13 |
| BOX485 package | 02.04.01.08 |
| BUFFER package | 02.05.00.04 |

Except THR, MCU versions are package filenames, not independently verified running versions. Original bootloaders retained; no changes to heater safety thresholds, motion limits or Box firmware.
