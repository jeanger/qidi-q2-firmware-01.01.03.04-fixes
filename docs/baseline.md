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

During the original audit, only the THR version was verified at runtime. Other MCU versions in the table came from package filenames. The original bootloaders, heater safety thresholds, motion limits and Box firmware were retained at that stage.

On 17 December the same printer reported main MCU `02.01.01.09`, THR `02.02.01.08` and Box MCU `KLP_MCU_MKS_V2_1.1.3` at runtime. The Box MCU string and Box package version describe different items. See the [separate acceleration trial](08-m204.md) and [sensor checks](09-electronics.md).
