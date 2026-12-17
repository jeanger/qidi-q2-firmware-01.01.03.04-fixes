# F09 — Q2 electronics temperatures and a mainboard startup failure

On 17 December 2026 the [audit printer](baseline.md) ran QIDI's Klipper
fork with the earlier [THR sampling correction](01-accelerometer.md).
The [monitoring include](../patches/klipper/q2_temperatures.cfg) contains
only the two working sensor sections. Neither controls a heater or fan.

| Source | Observation on this Q2 |
|---|---|
| Host SoC | `temperature_sensor Host_CPU` and Linux `thermal_zone0` (`soc-thermal`) both read 32.6 °C in a paired check. Moonraker later held 448 samples and Fluidd showed 32.2 °C. |
| Toolhead MCU | `THR`, STM32F103xE, 02.02.01.08. Klipper reported ready and 22.47 °C (22.35–22.59 °C at that check). The driver uses nominal conversion constants. Use this for trends, not nozzle temperature. |
| X / Y stepper drivers | Individual TMC2240 register reads returned 21.9 / 19.4 °C. Idle API fields had been null. These readings were taken separately from the other measurements. |
| Mainboard MCU | STM32F407xx, 02.01.01.09. Adding a dedicated MCU sensor halted Klipper during connection. Rolled back. |
| Box MCU | STM32F401xC, KLP_MCU_MKS_V2_1.1.3. Internal MCU temperature untested. Existing Box heater readings are separate. |

## Mainboard sensor failure and recovery

**Leave the mainboard sensor disabled.** Selecting `temperature_mcu` on
`mcu` led to this shortened diagnostic on the tested unit.

```text
temperature_mcu.py, line 144, in config_stm32f4
ZeroDivisionError: float division by zero
```

The two calibration readings used for the 30 °C and 110 °C points were
equal at the division. The log did not contain their raw values. The code
performs this calculation before optional manual calibration. The exception
alone does not identify a faulty chip, its manufacturer or a readout fault.
Restoring the previous host-only include and restarting Klipper returned it
to `Ready`. The Box uses the same driver branch. Its internal MCU sensor was left disabled.
No driver patch or custom shutdown thresholds are provided.

## Checking readings

With the host section loaded, confirm the Linux zone type and compare its
millidegree value with the Moonraker response. The two reads may differ
slightly in time. These SSH checks only read state.

```sh
cat /sys/class/thermal/thermal_zone0/type /sys/class/thermal/thermal_zone0/temp
curl -fsS 'http://127.0.0.1:7125/printer/objects/query?webhooks=state&temperature_sensor%20Host_CPU&temperature_sensor%20Toolhead_MCU'
```

Check for fresh readings over time. In the inspected host driver a read
exception stops sampling and can leave the last displayed value stale.
If Fluidd hides a sensor, check `heaters.available_sensors` and
`/server/temperature_store` in Moonraker. The QIDI interface has an
[Enable Full Display option](https://wiki.qidi3d.com/en/Q2/Bed-Mesh-Data)
under General. The exact reason for the initial display issue was not isolated.

Adding THR monitoring was followed by one automatic THR configuration CRC
restart and a temporarily missing mainboard USB port. All three MCUs
reconnected. A subsequent unchanged restart showed neither error in the
filtered log. Repeated failures warrant a rollback and log review.

## Board fan decision

The original controller fan watched Z, Z1 and the extruder heater with a
30-second idle timeout. Both Z drivers were enabled during an idle snapshot.
The reported speed was 1.0 with no RPM feedback, so actual rotation was not
verified. Adding X/Y would matter when those drivers alone require cooling.
No change to the fan was applied. Load temperatures and cooling benefits
remain unmeasured.

On this printer the following Fluidd console queries worked even when
periodic status was unavailable. Verify the driver types before using them.

```gcode
DUMP_TMC STEPPER=stepper_x REGISTER=ADC_TEMP
DUMP_TMC STEPPER=stepper_y REGISTER=ADC_TEMP
```

See [installation and rollback](../patches/klipper/README.md).
