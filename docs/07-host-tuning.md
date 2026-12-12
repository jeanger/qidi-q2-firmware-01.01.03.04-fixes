# F07 — Optional host tuning

These are local decisions, not universal defects or performance guarantees.

| Change | Local implementation |
|---|---|
| Journald | SystemMaxUse=64M, SystemMaxFileSize=8M, RuntimeMaxUse=32M, RuntimeMaxFileSize=4M |
| CPU policy | Klipper CPUs 1–2; Moonraker, qidi-client, nginx, Crowsnest CPU 0; nginx Nice=1, Crowsnest Nice=2 |
| IRQ policy | irqbalance excludes selected toolhead UART/USB IRQs; observed affinity 2,3,3 |
| qidi-tuning | Restart=no, RemainAfterExit=yes; active/exited verified |
| makerbase-byid | ConditionPathExists=/root/mcu-id.sh (missing) |
| lightdm | Disabled after startup failures |
| root filesystem | Async/noatime persisted |
| hostname | Locally changed |

Separate application logs occupied 239 MiB; one daily Klipper log 91 MiB. Journald limits do not apply. Investigate sources before reducing diagnostics.

Hardware/kernel/service-specific CPU/IRQ mapping; no controlled performance benchmark. Idle snapshot ~330 MiB available RAM, zero invalid MCU bytes, nine retransmitted bytes per MCU unchanged across five samples, SRTT ~1 ms, print_stall=0. Not peak-load evidence. No thermal or motion limits changed.
