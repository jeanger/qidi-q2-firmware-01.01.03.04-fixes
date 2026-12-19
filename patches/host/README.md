# Optional host configuration templates

These settings were used on the audited unit. They are optional, not universal fixes. Inspect original unit definitions and all existing drop-ins first. Back up the relevant configuration and service state outside the printer. Work only on a cold, idle printer.

| Selection | Source | Destination |
|---|---|---|
| journald | journald/90-q2-local.conf | /etc/systemd/journald.conf.d/90-q2-local.conf |
| tuning-log | qidi-tuning/90-q2-local.conf | /etc/systemd/system/qidi-tuning.service.d/90-q2-local.conf |
| tuning-once | qidi-tuning/91-q2-once.conf | /etc/systemd/system/qidi-tuning.service.d/91-q2-once.conf |
| byid | makerbase-byid/90-q2-local.conf | /etc/systemd/system/makerbase-byid.service.d/90-q2-local.conf |

From the repository root, preview one selection:

```sh
bash tools/install_host_dropin.sh journald
```

After reviewing and backing up, run as root with the additional flag --apply. The helper checks the staged firmware manifest and refuses to replace an existing destination. Applying also requires a cold/idle Moonraker status snapshot; see the [shared preflight requirements](../README.md). It does not reload systemd, restart services, or reboot. Independently confirm the installed version on the printer UI. The helper itself has not yet been tested on the printer.

- journald: limits journal storage, not separate Klipper/Moonraker logs.
- tuning-log: reduces diagnostic output; omit if investigating tuning failures.
- tuning-once: assumes the observed short-lived Type=simple startup script.
- byid: relevant only if the original unit references the missing /root/mcu-id.sh; check that MCU device identification still works.

Inspect systemctl cat and systemctl show after systemctl daemon-reload. Activate only while cold and idle, preferably through a planned reboot. Confirm printer readiness, correct MCU communication and relevant service logs. For rollback, compare the installed file against the original template; remove only the specific file created by this procedure, reload and reboot while idle. Restore any pre-existing configuration from backup rather than deleting it.

A separate optional [configuration writeback path/service pair](network-filesystem.md#optional-configuration-writeback-mitigation-f03--audit-a-04) is installed manually, not through the drop-in helper. A test-file trigger and two normal SAVE_CONFIG triggers were observed on one device (operator report); SAVE_CONFIG_QD triggering, reboot persistence and power-loss durability remain unverified.

See [filesystem and network workarounds](network-filesystem.md) for the optional Rockchip/root mount, TCP ADB, remote services and Ethernet MAC helpers. CPU/IRQ and SSH remain documented manual changes.
