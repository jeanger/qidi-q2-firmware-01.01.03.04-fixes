# Mainboard MCU — 02.01.01.09

The report classifies the examined mainboard application as Klipper-derived with a Cortex-M4 build target of STM32F407xx. It cites community notes identifying GD32F425 hardware; the exact physical chip was not verified. The version matches the historical mainboard identification on the audited Q2, not a read-back verification of installed bytes.

## Host / board boundary

```mermaid
flowchart LR
    H[Klipper host / toolhead planner] --> Q[Step generation / MCU messages]
    Q --> MB[Mainboard MCU]
    MB --> A[X / Y / Z motion I/O]
    MB --> P[Configured bed and chamber peripherals]
    MB -. Sensor and status feedback .-> H
```

The host performs motion planning, movement queueing and control-loop coordination; the MCU executes timed hardware I/O and reports relevant device state. The earlier code and dictionary inventory identifies vendor-specific interfaces for sensors and additional peripherals, including support for closed-loop motor communication. The presence of these interfaces does not mean the audited Q2 uses closed-loop motors.

The private MCU report compared the vendor application with a matching upstream-oriented reference build and identified both equivalent and differing functions. It reports a different compiler optimization profile from the other Klipper-derived images; this is a build characteristic, not on its own a performance diagnosis.

Synthetic tests exercised ordinary step execution and selected device responses. Abnormal timing and other safety-sensitive differences from upstream remain under private review; no motion artifact or recorded print failure has been attributed to them. The real motor/driver dynamics and full electrical protections were not modelled.

The expanded study reports comparisons with older application images and additional emulation of a community bootloader dump. The original update image does not contain the installed bootloader, and the community dump is not a read-back from the audited board. No installed bootloader identity, update safety or recovery procedure follows. See [extended emulation](extended-emulation-2026-12-25.md). No flashing or host migration is recommended.

See [firmware inventory](firmware-inventory.md), [host architecture](../reverse-engineering/system-architecture.md) and [validation](validation.md).
