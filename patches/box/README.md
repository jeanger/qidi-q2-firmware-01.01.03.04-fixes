# QIDI Box heater settings and target checks

18 December 2026 · Experimental paired change for QD_Q2_SOC_01.01.03.04_20261123_Release_NA. One modified Q2 with one Box running KLP_MCU_MKS_V2_1.1.3.

**Review [both changes](F10-F11.patch) together.** Restoring the input field alone leaves a gap in server-side validation. A configured ceiling is not a drying recommendation. Follow the manufacturer's operating limits for your Box, spool and filament. Keep all boundary tests offline.

## F10

Fluidd rejected a 45 °C entry for Heater Box1 with “Min or 0”. The parent box_config section contained the limits, but Moonraker returned no temperature settings for the generated heater. The dynamic wrapper recorded configuration reads in a separate dictionary. F10 shares the parent's access tracking for heater_generic only.

Credit to muchak1994-lpg for [QIDI issue 23](https://github.com/QIDITECH/QIDI_Q2/issues/23) and the [related implementation](https://github.com/muchak1994-lpg/qidi-q2-0204-tweaked/blob/0fc11f53d1122459c6391c7bb9db195e01efad78/modules/box-fixes/module.json).

## F11

In the examined fork, the command handler checked the target limits specifically for the chamber. The generic setter only checked sensor limits. Offline tests confirmed that the Box could accept a target above its configured target ceiling within the sensor range.

For numbered heater_generic heater_boxN instances, F11 requires an explicit target maximum and finite, consistent limits. Nonzero targets must be finite and inside the intersection of the sensor range, configured target range and positive temperatures. Zero remains off.

**A rejected direct request leaves the previous target active.** An invalid internal alter_target request sets the target to zero and logs a warning. This can interrupt PID calibration. The patch leaves sensor thresholds, PWM, PID and shutdown code unchanged. A frontend may still display the sensor maximum.

## Evidence

After restarting the Klipper service with both files, Klipper reported ready. Box1 reported 17.82 °C, zero target and zero power. Moonraker exposed sensor limits of −100 to 100 °C and target limits of 0 to 90 °C. The verify_heater section reported is_box_heater enabled. Visibility alone does not demonstrate protective operation.

Fluidd accepted 40 °C without the warning and displayed 100% requested power. The operator reported that zero also worked. The zero-power API reading above preceded that test. There was no separate post-test power capture, sustained drying test, cold boot validation, physical multi-Box test or hardware boundary test.

### Read-only follow-up (19 December 2026)

The operator reported the string `set_temp` in box2base.so, box_extras.so, closed_loop.so and heater_air_core.cpython-39-aarch64-linux-gnu.so. This makes direct setter calls from proprietary components plausible, but neither establishes calls on Box heater instances nor proves that every target-setting path passes the F11 guards. No "Invalid target for" or "Invalid internal target" matches were reported in the searched klippy.log* files. This is not evidence of complete runtime coverage or absence of invalid requests. Keep boundary testing offline.

## Offline verification

Use a trusted checkout, Python 3.9+ and GNU patch as an unprivileged user on a separate computer. Supply private byte-for-byte copies of box_config.py and heaters.py from klippy/extras. Preserve CRLF. Review the [SHA-256 manifest](hashes.json) and test code before running. The suite executes the verified modules with mocked hardware.

```sh
python3 -I -B patches/box/test_offline.py /path/to/private/originals
```

The runner applies and reverses the patch in a temporary directory, checks both sets of hashes and runs 12 tests including wrapper registration, direct and internal target handling, and unaffected heater paths. It leaves the originals untouched. Stop on any mismatch.

To prepare review copies after passing the tests, run from the repository root with a fresh destination outside the checkout.

```sh
(
  set -eu
  src=/path/to/private/originals
  dst=$(mktemp -d)
  cp "$src/box_config.py" "$src/heaters.py" "$dst/"
  patch --binary --batch --forward --fuzz=0 -p1 -d "$dst" < patches/box/F10-F11.patch
  (cd "$dst" && sha256sum box_config.py heaters.py)
  echo "$dst"
)
```

## Maintenance and recovery

Follow the [maintenance precautions](../README.md). Confirm the exact installed version, active service path and original hashes. Keep verified off-device backups and independent recovery access. Block new jobs and confirm idle, cool, all heaters off, no pending saves. Stop Klipper and verify the process exited before replacing either file. Use both reviewed files together, preserving ownership and permissions. Verify both installed hashes against the patched manifest before starting the service.

Check ready state, all heater targets and power at zero, and the expected Box settings. On startup failure or unexpected readings, keep the machine out of use. With heating off and Klipper stopped, restore both backups, verify original hashes and permissions, then restart and repeat the idle checks. Reassess after any firmware update.

The heaters.py changes dated 18 December 2026 are distributed under [GNU GPLv3](COPYING). Original heaters.py copyright 2016–2020 Kevin O'Connor. See the [repository licensing notes](../../LICENSING.md) for vendor material.
