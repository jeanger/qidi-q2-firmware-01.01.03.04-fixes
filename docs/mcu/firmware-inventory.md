# MCU application inventory — package 01.01.03.04

Source: the separate MCU research archive, firmware inventory and upstream comparison (25 December 2026). The report states that the five image sizes and hashes matched a package manifest considered during research. The original images and manifest are not included here; their identity has not been independently checked for this publication.

| Application | Version | Bytes | Family / declared target | Connection family | Audited device |
|---|---|---:|---|---|---|
| Mainboard | 02.01.01.09 | 40,388 | Cortex-M4; dictionary target STM32F407xx | USB / Klipper | Reported version matches |
| Toolhead | 02.02.01.08 | 35,056 | Cortex-M3; dictionary target STM32F103xe | UART / Klipper | Reported version matches |
| USB Box | 02.03.01.13 | 33,776 | Cortex-M4; dictionary target STM32F401xc | USB / Klipper | Reported version matches |
| RS485 Box | 02.04.01.08 | 51,721 | Report infers GD32F30x family | UART / RS485 subsystem | Not part of audited USB Box setup |
| Buffer | 02.05.00.04 | 8,800 | Report infers GD32E230 class | UART / dedicated subsystem | Not part of audited USB Box setup |

Dictionary targets are build declarations, not physical part markings. The report cites community board notes identifying GD32F425 and GD32F303 for mainboard and toolhead respectively; the actual chips on the audited printer were not inspected for this work. The RS485 and Buffer classifications are inferred from register use, instruction set and peripheral layout. Do not select or flash firmware from the family labels in this table.

## Firmware ancestry

The first three images are Klipper-derived. The other two were classified by the report as distinct MCU application implementations rather than Klipper protocol endpoints.

The best agreement in the reported MCU comparison was with upstream revision `589bd64ce` (June 2024). This is separate from the host-tree candidate `d7d9092a920b` (August 2024) in the earlier [host research](../upstream-comparison/README.md). Neither result establishes a single exact vendor fork point; later changes may have been mixed into vendor builds.

| Image | Reported identical functions | Same instruction sequence with different constants | Different in comparison |
|---|---:|---:|---:|
| USB Box | 65 | 31 | 33 |
| Toolhead | 64 | 31 | 34 |
| Mainboard | 154 | 63 | 74 |

These counts describe the selected function matching between vendor images and reference builds, not a count of bugs or an exhaustive map of all functions. Compiler settings/inlining affect comparison. Exact source identity is not proven.

## Package versus running image

The separate research report describes raw Cortex-M application images and excludes the actual bootloaders. The reported running MCU version labels align with the examined mainboard, toolhead and USB Box application versions. That is stronger than package presence alone, but is not a read-back hash of the installed flash. The bootloader of this actual printer was not read for this project.

A later USB Box image 02.03.01.21 appears in separate community research; it was not supplied to this analysis. Its behavior must not be assigned to 02.03.01.13. No migration or cross-version equivalence is established.

See [validation and limitations](validation.md), [baseline](../baseline.md) and the [research map](README.md).
