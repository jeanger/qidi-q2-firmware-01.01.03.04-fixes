# Toolhead MCU — 02.02.01.08

The report classifies the toolhead application as a Klipper-derived Cortex-M3 build with an STM32F103xe dictionary target. Community notes identify a GD32F303 board; the physical part was not inspected here. Historical MCU identification matches this application version on the audited Q2.

## Local peripherals and host integration

```mermaid
flowchart TD
    HOST[Klipper host / probe and extruder objects] --> TH[Toolhead MCU]
    TH --> E[Extruder movement]
    TH --> T[Hotend and fan I/O]
    TH --> L[Load-cell ADC interface]
    TH --> A[Accelerometer / other configured sensing]
    L -. Probe data and trigger reporting .-> HOST
    TH -. Status .-> HOST
```

The host owns toolpath planning, material-operation coordination, calibration procedures and control-loop orchestration. The toolhead MCU handles scheduled extruder motion and local hardware interfaces. Its firmware includes vendor load-cell command families for CS1237 and HX711-related interfaces; the configured sensor path, not the mere presence of command code, determines actual use.

The private report identifies MCU-side load-cell trigger processing; the expanded study exercised a synthetic CS1237 converter interface with normal readings and abnormal responses. This is not a model of measured physical force or noise; probe accuracy, calibration, exact hardware thresholds and real trigger behavior remain unverified. Safety-sensitive findings remain private. The earlier host analysis describes the corresponding `air` and `cs1237` native extensions. See [native module inventory](../reverse-engineering/module-inventory.md).

The current report examined selected original functions and synthetic device responses. A passing simulation does not establish real thermal, probing or motion behavior; safety-sensitive results remain private. For the distinct, previously measured accelerometer investigation, see [F01](../01-accelerometer.md). No new accelerometer measurement, flash or calibration was performed as part of this MCU analysis.

The application excludes the actual installed bootloader. The extended study examined a community bootloader dump in emulation, not an installed-board read-back. Physical recovery and compatibility are unverified. See [extended emulation](extended-emulation-2026-12-25.md). Community replacement firmware is comparison material only. No firmware changes or deployment recommendation accompany this report.

See [firmware inventory](firmware-inventory.md), [system architecture](../reverse-engineering/system-architecture.md) and [validation](validation.md).
