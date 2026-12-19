# F13 — Bounded probe retries and re-zero order

18 December 2026 · QIDI Q2 · QD_Q2_SOC_01.01.03.04_20261123_Release_NA

The stock Python probe session increments its retry counter when a sample set exceeds the configured tolerance, then resets the counter to zero on the first retry. With a positive retry budget, repeatedly rejected sample sets can therefore repeat indefinitely without exhausting the configured retry count. It also calls home_zero before the normal retract.

[F13.patch](F13.patch) retains the retry count and calls home_zero after the rejected set has been discarded and the configured retract completed. It requests wait_moves and schedules 50 ms dwells before and after the zero call. These calls do not establish that the proprietary sensor implementation has physically settled. Successful samples, tolerance, retry configuration, speeds, offsets and endstop logic are unchanged. If the retry budget is exhausted, the original error is raised before the retract for that iteration. The patch does not add a retract on error.

Credit to the [Q2 Tweaked probe retry module](https://github.com/muchak1994-lpg/qidi-q2-0204-tweaked/blob/0fc11f53d1122459c6391c7bb9db195e01efad78/modules/probe-retry-fix/module.json) for identifying this issue and the repair approach. That module credits Valve-Oil (thelegendtubaguy) and the Max4/Plus5 work. Its stock probe.py for 01.01.02.04 matches the original hash on this 01.01.03.04 test device. This is a separate, narrowly scoped implementation; matching this one file is not proof of firmware-wide compatibility.

## Interaction with F15

On 19 December the operator reported `on_error_gcode: CANCEL_PRINT` at line 569 of printer.cfg. A probe retry exhaustion during PRINT_START can therefore reach CANCEL_PRINT and save_zoffset. If this happens after the temporary Z reset but before the saved offset is reloaded, the original macros may persist the temporary zero over a nonzero saved offset. F15 guards that specific path; the reported macro and gcode_move.py hashes match the patched pair (including subsequent L01/F18 macro changes).

Review [F15](../z-offset/README.md) before applying F13; where the exact baselines and recovery conditions are met, prefer F15 before or alongside F13. This is a risk-based recommendation, not an installer dependency. No actual probe-fault cancellation or nonzero-offset loss was reproduced on the printer. Do not induce a fault to test it.

## Scope of the evidence

The Q2 uses probe_air, not the standard [probe] configuration. Its Python loader imports air.PrinterAirProbe. The live process mapped air, cs1237 and hx711 shared objects; strings in air refer to ProbeSessionHelper and WeighEndstopWrapper.home_zero. This supports reuse of the Python session helper but does not establish all runtime paths or the internal sensor semantics. No compiled extension is modified. Eight retained Klipper logs from 8–18 December contained no matching probe tolerance retry messages before the patch.

## Offline verification

Use an unprivileged Linux account with Python 3.9+, GNU patch, a reviewed checkout and your private copy of the exact stock Python module. Keep CRLF intact. The runner verifies the original, patch and patched file, reverses the patch and verifies the original again. It extracts the two relevant Python functions and executes them with mock printer dependencies. No actual motion or sensor access occurs.

```sh
python3 -I -B patches/probe/test_offline.py /path/to/stock/probe.py
```

| File | SHA-256 |
|---|---|
| Original | `4a670665d3c98cba44fb5ce57bad6abafbc4eb3a2cf02203630535da5dbc2da5` |
| Patched | `d4fc965febc015f59f48eaa310a4d60077868753bd2743f5de7cd333785ab6c7` |
| Patch | `83edf5c84c5345b4e3ceca2e9c0fd70eba53df20b2f068a01df8ff57dea28dd8` |

Ten offline tests cover the original counter reset, retry exhaustion, zero retry budget, success on the last permitted attempt, call ordering, tolerance equality, single samples, median, simulated failure during retry retract and unchanged normal operation. With a retry budget of ten, the stock function attempted twelve retries before the finite mock input ran out. The patched function raised the configured error after ten retries (22 probes with two samples per set).

## Device test

On one Q2 with QIDI Box, the exact patched module was installed after backup, hash and syntax verification with Klipper stopped. Klipper returned to ready, the sensor initialized, and G28 homed XYZ. The subsequent ordinary PROBE and PROBE_ACCURACY SAMPLES=20 completed at the center (135, 135 mm). The configured probe had two samples, 0.02 mm tolerance, ten retries, 3 mm retract, probe and lift speeds of 5 mm/s and average aggregation.

| Check | Result |
|---|---|
| PROBE samples | 0.006250, -0.005937 mm |
| PROBE result | 0.000156 mm |
| PROBE_ACCURACY, 20 samples | Range 0.011250 mm |
| Standard deviation | 0.002498 mm |
| Klipper state and homing | Ready, XYZ homed |

See the [transcribed measurements](../../evidence/probe/README.md). No rejected set occurred in the observed normal PROBE. The accuracy command uses individual measurements, not the multi-sample retry path. There is no controlled stock comparison. The retry correction itself is verified only offline, not through an induced sensor fault. A later Voron cube completed according to the operator, but looked worse than the earlier post-toolhead-fix cube. No matching retry messages were found in the retained logs. Several changes intervened, including the 6000 acceleration trial; no cause has been isolated. See [F08 follow-up](../../docs/08-m204.md#follow-up-print-observation). Isolated full-mesh validation, long-term reliability and live rollback remain untested. Do not induce a physical failure or tighten the tolerance just to force a retry.

## Preparation and recovery

Prepare a separate review copy only after the offline suite passes. Compare the digest against the patched row above.

```sh
(
  set -eu
  dst=$(mktemp -d)
  cp /path/to/stock/probe.py "$dst/"
  patch --binary --batch --forward --fuzz=0 -p1 -d "$dst" < patches/probe/F13.patch
  sha256sum "$dst/probe.py"
)
```

The optional [L02 English localization extension](../localization/README.md) uses exactly the F13-patched probe.py as its baseline. If L02 is installed, roll it back before changing or rolling back F13. With L02 0.2.1 this also works while [F18](../pause/README.md) remains installed; F18 does not need to be removed for an F13 rollback. Do not apply a motion-related fix merely as a dependency for a cosmetic change.

Follow the [maintenance precautions](../README.md) and [interactive maintenance rules](../../AGENTS.md). If there is no relevant fault on a working printer, retaining the original is reasonable. Confirm the active installation and original hash, ensure exclusive physical control and a recovery route, and verify cold idle state with zero heater targets and no pending settings. Back up the exact module and configuration/calibration data privately on and off the device; verify the backups. Stop Klipper and verify it has exited before replacing the module at the verified active path (recorded device: /home/qidi/klipper/klippy/extras/probe.py). Preserve ownership, permissions and line endings, check syntax using the service interpreter and verify the installed digest before starting Klipper again.

Check readiness and logs. With separate operator approval, physical clearance and supervision, confirm normal homing and probing. Do not continue if motion, temperatures or sensor readings are unexpected. In case of failure, stop safely and restore the verified original module with the service stopped and the machine idle, cold and under exclusive control. Check its digest and metadata, restart and verify readiness. Never bypass sensor or motion protections to get a successful test.

Changes dated 18 December 2026 to probe.py (Kevin O’Connor, 2017–2024) and the test runner are distributed under [GPLv3](../box/COPYING). Retain the original notices.
