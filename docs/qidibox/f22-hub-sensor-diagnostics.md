# F22 — QIDI Box hub-sensor diagnostics

**Status: open investigation.** A persistent filament-detected indication is documented, but a defective hub sensor has not been established. This note supplements [F22 incident history](../22-box-unload-recovery.md) and the [state-machine analysis](f22-unload-state-machine.md). It is not a hardware repair procedure or a firmware patch.

## Device and incident

- One modified QIDI Q2 with one V1 QIDI Box.
- SoC package 01.01.03.04 (NA); mainboard 02.01.01.09, toolhead 02.02.01.08 and Box 02.03.01.13, as reported in the research baseline.
- Local macros and Python files are modified, including the F12 persistence change. The Box MCU firmware and compiled Box modules are reported unchanged. An interaction with the host modifications has not been ruled out; stock-only reproduction is pending.

On 24 December 2026, an end-of-print unload failed with QDE_004_009 (Extruder unloading failure) on physical slot 2 (internal `slot1`). The operator reports that two earlier prints that day unloaded normally.

The filament was pulled back completely from the visible path. The affected slot was visibly empty, its LED red, and the recovered filament end was clean and intact. This makes a broken-off piece less likely but does not prove that the interior of the hub is clear. Two further attempts and several restarts did not restore loading.

## Sensor observations and polarity

| Observation | Value | Interpretation |
|---|---|---|
| 23 December, earlier standby API snapshot | `b_endstop_state = 1` | Hub reports no filament in the examined V1 path. |
| 24 December, error-time text log | `b_endstop_state = 1` | Hub reports filament; the text log is inverted relative to the API. |
| 24 December, later failed-flow API snapshot | `b_endstop_state = 0` | Hub reports filament despite the operator's report of an empty visible path. |

The meaning of the two failed-flow observations is supported by the later offline V1 analysis; see [RE-003 correction](../reverse-engineering/research-update-2026-12-25.md). Do not compare the text log's numerical value directly with the API's value, or generalize this polarity to other firmware or Box variants.

No fresh, dated API sample after the failed manual state reset has been supplied for this note. Photographs of the accessible path and hub were mentioned in the operator's support draft, but have not been independently reviewed here. The LED and slot insertion fields are not independent measurements of the interior of the hub.

## Corrected inlet-transition interpretation (third-pass recheck)

The earlier hypothesis of a spool end during the print was withdrawn after the private host test harness was corrected to set both relevant print-state representations consistently. The report compares three inlet conditions during the original V1 end-of-print unload path:

| Inlet condition | Reported offline behavior | Fit to incident |
|---|---|---|
| Empty before unload | Ends before the recorded failure pattern; no increment | Does not fit that tested path |
| Becomes empty during unload | QDE_004_009 and recorded counter pattern | Fits |
| Remains occupied | QDE_004_009 but different runout-counter state | Does not fit |

The historical counter and repeated retraction commands are consistent with the middle case. The exact slicer end command is not in the log; a different controller entry point can behave differently. The transition was inferred from logs and original-module emulation, not directly measured. A spool end during printing is less plausible, not conclusively impossible. The intact filament and persistent occupied-hub indication strengthen the hypothesis of a sticking detector or signal-path fault.

The expanded [USB Box MCU study](../mcu/extended-emulation-2026-12-25.md) reports initial switch-level transmission at configuration and repeated standard input reports in the synthetic model. If the installed host processes those reports correctly, a purely stale input from before reconfiguration becomes less plausible. Actual switch state, wiring and host interpretation remain unverified. A saved logical slot marker is not a raw input reading.

## Fourth-pass recheck — historical MCU startup observations

The latest private study identifies the initial switch-level report from the Box MCU separately from the API/default host state. Its historical log analysis found 36 complete startup-report groups:

| Period | Reported hub input high (empty) | Reported hub input low (filament) |
|---|---:|---:|
| Before the incident, selected earlier starts | 30 | 1 |
| After the incident | 0 | 5 |

Three of the five post-incident starts were reported as cold starts. These are aggregate historical observations, not newly performed measurements. The original-module and MCU emulation supports the identification of the hub report in the examined V1 configuration. See the [V1 state model](v1-state-model.md) for the distinction between startup reports, API status and error-time logs.

The low input at repeated starts substantially weakens the earlier hypothesis of a purely retained host sensor state. It supports a persistent physical/electrical input-path problem, but a specific failed switch, mechanism, wiring or board has not been located. An open circuit would normally produce the high reading in the modeled simple pull-up switch path; the actual sensor type and circuit have not been independently inspected, so wiring faults cannot be generally excluded. The initial trigger and real-world recovery remain open.

The private study also reports that a later successful normal load with the hub reporting clear can update the stale logical marker without directly editing saved variables. This is an offline result, not a recovery instruction. The earlier manual reset remains withdrawn; use manufacturer guidance for a suspected sensor fault.

## Separate failure layers

| Candidate | What remains to be established |
|---|---|
| Filament remnant or mechanically sticking hub detector | The internal passage and sensor mechanism have not been inspected under a manufacturer-approved procedure. |
| Sensor, connector, cable or controller-board fault | Repeated historical startup input readings strengthen this candidate; no physical component or signal-path fault has been localized. |
| Host-side signal interpretation or stale state | Initialization ambiguity remains a separate software issue; the repeated MCU startup input readings make solely retained host state less plausible for this incident. Stock-device behavior remains unverified. |
| Secondary software validation defect | The earlier empty-string reset caused a subsequent Load shutdown; the missing slot-name check is independently documented in F22. It is not evidence that the sensor itself has failed. |

The persistent loaded-slot marker and the hub indication are different observations. Clearing a marker is not a sensor test, and the failed reset is not a recovery procedure.

## Read-only evidence collection

Use the [existing F22 read-only Moonraker query](f22-unload-state-machine.md#read-only-next-diagnostic) on the identified printer while cold and idle. Record the date, exact firmware/Box variant, API source, physical slot, visible path, LED state, hub and extruder values, controller readiness and relevant saved markers. Compare like-for-like API snapshots. For existing startup logs, the [V1 state model](v1-state-model.md) explains how the identified MCU report differs from the API. Missing/incomplete fields or unidentified messages are not sensor readings.

Do not force a load/unload, deliberately cause a filament jam, modify saved variables, disconnect a live connector or bypass a detector. If the reported state remains inconsistent, keep the machine out of service and seek manufacturer guidance. Follow [AGENTS.md](../../AGENTS.md).

## Manufacturer clarification requested in the proposed support inquiry

- Approved method to access, inspect and, if needed, clean the hub and detector without damaging the mechanism.
- Supported diagnostic method to distinguish mechanical sticking from a sensor, wiring, connector or board failure, including whether the API value reflects the raw input or a processed state.
- Identification and replacement of the affected sensor or hub assembly if a hardware fault is confirmed.

Support response, component inspection, fresh sensor measurements and replacement outcome: pending. No disassembly, further device test, repair or new firmware modification has been performed for this documentation update.

**Evidence level:** historical device observations, operator report and reported offline analysis. No proof of a defective sensor, product-wide failure rate or validated recovery. No private support correspondence, identifying device information, photographs, raw logs or vendor binaries are published here.
