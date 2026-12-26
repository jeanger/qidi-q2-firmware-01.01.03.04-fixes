# RE-051 — Auto-Reload and tool-change shutdown

25–26 December 2026. **Offline reproduction and experimental correction; startup and activation observed on one modified Q2. No physical validation of the defect correction and no public installable patch.**

## Scope and symptom

The V1 USB QIDI Box host controller can encounter an internal exception when the end of the currently feeding spool has already passed its inlet and a tool change begins before the ordinary automatic replacement completes. This was reproduced in a host-side model of the QIDI Q2 SoC package 01.01.03.04 with Box firmware baseline 02.03.01.13. The copied controller modules were original; the broader host/configuration baseline was modified, including the previously installed F12 Python change. A fully stock printer and other firmware revisions have not been independently tested.

The original-module runs reported:

```text
AttributeError: 'BoxExtruderStepper' object has no attribute 'loaded_stepper'
Transition to shutdown state: Internal error on command:"T_MANAGER"
```

This terminates the simulated print through a Klipper shutdown. It is a different finding from [F19 silent feed loss](../19-box-sync.md) and [F22 unload/hub-input failure](f22-hub-sensor-diagnostics.md). It is not attributed to either recorded device incident.

## Technical interpretation

The analyzed reload path is already holding a Box stepper object when it attempts an additional attribute lookup. The expected attribute does not exist on that class in the examined modules. An isolated, reversible Python-side compatibility experiment supplies the expected object reference without changing the compiled modules. The targeted exception then disappears and the original workflow can continue.

This supports a specific object-interface defect in the tested path. The experimental attribute is available class-wide, so its possible effect on additional callers remains a review item. A direct correction to the erroneous reference in the vendor source would have a narrower scope. No experimental implementation or installation instructions are provided here.

## Test method

The operator repeated selected research scenarios in the [local ARM64 host lab](offline-test-environment.md): x86-64 Ubuntu/WSL, Debian 11 ARM64 userspace, QEMU, Python 3.9.2 and Bubblewrap isolation. The original host modules and Klipper reactor execute in file-output mode, with simulated filament positions, switch events, MCU replies and a virtual clock. Tool-change scenarios used the command order derived from the examined slicer template, with a shortened flush in the model.

The comparison uses identical inputs with and without the single diagnostic extension. It is a separate operator-run repetition of the research model, rather than a newly independent model of the physical mechanism. Full logs and native code are kept private. The results below are summarized from the recorded terminal test outputs.

| Scenario | Original modules | With isolated experiment |
|---|---|---|
| Spool end before tool change, compatible materials, model position A | AttributeError; shutdown | Ready; no reported error |
| Same timing, different material profiles | AttributeError; shutdown | Ready; intended QDE_004_022 pause |
| Compatible materials, model position B | AttributeError; shutdown | Ready; simulated print complete; next slot synchronized |
| Different material profiles, model position B | AttributeError; shutdown | Ready; intended QDE_004_022 pause |
| Auto-Reload disabled, position A | Ready | Identical final model output |
| Regular tool change (template-derived command order) | Normal transition | Matching state, motor steps and later synthetic wrapping response |
| Regular automatic spool replacement | Next slot selected, print continues | Identical recorded movements and final state |

The two positions are choices in the filament model, not measured physical distances or real-time intervals. In all four exception scenarios the experiment recorded exactly one access to the supplied attribute. The normal tool-change and spool-replacement comparisons recorded none. The no-replacement case reports QDE_004_022 ("No replaceable slot found") and pauses rather than crashing.

A separate continuation test after the modeled error pause, using the original resume workflow, switched to the intended next tool slot, restored synchronization and Buffer monitoring, cleared the tool-change marker and completed the synthetic print. No physical spool replacement was simulated or tested. Cancellation also returned control without a Klipper shutdown; complete cancellation/next-print cleanup remains open.

## Regression and lifecycle evidence

Six additional paired scenarios returned exactly equal final recorded results (modeled state, Box movements and event log), with zero accesses to the added attribute in each experimental run:

- Ordinary Load/Unload
- Ordinary printing and Buffer response
- Two inlet insertion events
- Pause/Resume around a modeled spool-end event
- Modeled switch bounce near Auto-Reload
- Tool change after spool end with Auto-Reload disabled (negative control)

These are six comparison cases, not six successful real prints. Original defects outside RE-051 may exist in both sides of a comparison. The intentional wrapping input in the tool-change control produced the same expected wrapping response in both runs.

A separate full-host lifecycle test exercised startup, internal Klipper restart with the experiment still configured, and restart after removing its section from the temporary RAM configuration. All three stages reached ready. The alias was removed on disconnect, re-created on the second startup, and absent on the final startup. This tests in-process extension cleanup, not a physical power cycle.

The legacy private simulation runner can exit with status zero after catching an internal Klipper failure. Explicit shutdown/readiness markers and final state were checked; the process exit status alone is not evidence of success.

## Combined offline regression follow-up — 26 December 2026

The operator repeated selected tests with the private experimental RFID replacement present in both comparison trees. The only comparison variable was whether the RE-051 compatibility extension was enabled. At this stage the experiment remained restricted to the isolated host lab; no printer installation had yet been performed for RE-051.

| Scenario | RFID replacement only | RFID replacement plus RE-051 experiment |
|---|---|---|
| Compatible spool end before tool change | Original missing-attribute exception; Klipper shutdown | Ready, one access to the compatibility attribute |
| Different material profiles, same modeled timing | Klipper shutdown | Ready, intended `QDE_004_022` response; one access to the compatibility attribute |
| Auto-Reload disabled (negative control) | Ready | Ready, identical final modeled output |
| Ordinary Load/Unload | Completed | Identical final modeled output |
| Two valid RFID tags | All five fixture checks passed | All five fixture checks passed; identical final modeled output |
| Only the second RFID tag valid | All five fixture checks passed | All five fixture checks passed; identical final modeled output |
| No valid RFID tags | All five fixture checks passed | All five fixture checks passed; identical final modeled output |

The five non-defect comparisons had byte-identical recorded `FINAL` lines, including modeled final state, motor movements and event history. The three RFID cases also had matching mock query counts, slot material/color values and timeout-message attribution. These are comparison results within a shared simulation, not physical measurements. The two failure cases demonstrate avoidance of the specific shutdown within this model; the error response in the incompatible-material case is the intended outcome, not a successful automatic replacement.

An additional lifecycle run with the combined experiment reached ready at startup, after an internal restart, and after removing the temporary configuration section and restarting. The probe confirmed the extension's attribute was present and returned the expected object in the first two stages, and absent in the final stage. All explicit lifecycle completion markers were present; the process returned zero. A startup debug traceback was present, but its cause was not separately checked in this run. Earlier lab startup tracebacks were attributable to version lookup with Git absent. No lifecycle failure or shutdown was shown in the later test excerpt.

The compatibility checks were adapted for the privately tested module combination while retaining the offline-only guard. The original standalone experiment was preserved. The combined result does not resolve the earlier RFID hardware failure described in the [research checkpoint](research-checkpoint-2026-12-26.md), establish compatibility with any other build, or establish general hardware deployment readiness. The class-wide scope of the alias and the remaining physical and cancellation/next-print validation gaps still require review.

This is a documentation-only checkpoint. Build identifiers and fingerprints, private source, binaries, full logs and installation procedures are intentionally not distributed.

## Limited device startup observation — 26 December 2026

Following the offline comparison, a separately enabled, private hardware trial was started on the operator's Q2 with the experimental RFID replacement already installed. Before the service restart the printer was ready and idle, the virtual SD job was inactive, and all reported heater targets and power outputs were zero. The original configuration was backed up and the off-device copy was verified against it.

The RE-051 experiment was added as a reversible host-side Python extension with an explicit configuration opt-in. No proprietary module or MCU firmware was replaced as part of this RE-051 change. The compatibility checks matched the installed module combination. The operator recorded the following startup results:

| Observation | Result |
|---|---|
| Klipper state after service restart | Ready |
| RE-051 extension status | Active |
| Inactive reason | Empty |
| Compatibility-attribute access counter | 0 |

This confirms startup and activation on that particular device combination, not that RE-051 has been corrected on physical hardware. No access to the compatibility attribute has yet been observed on the printer, and no subsequent completed print or physical runout/tool-change recovery has been reported for this trial. Hardware protection behavior and the earlier RFID device failure remain unvalidated. The offline-only experiment was retained separately.

No public executable, private source, build identifiers, fingerprints or installation procedure are being released. This is an operator-specific trial, not a recommendation to deploy the extension on other printers.

## Remaining work

- Inspect the additional call sites and look for a more narrowly scoped correction with exact version checks.
- Expand state and lifecycle assertions, including the remaining cancellation and physical-replacement model gaps. Independently validate the model assumptions.
- Preserve the original hardware protections and test separately against matching local versions. A simulated print completion cannot establish actual filament delivery, real motor timing, heater behavior or safe mechanical recovery.
- No general deployment approval: there is no public patch or supported recovery sequence for RE-051. The existing [F22 investigation](f22-hub-sensor-diagnostics.md) remains separate. Only supervised ordinary operation and existing incident observations are appropriate for the private trial; do not intentionally provoke a hardware fault.

For diagnosis, record the installed versions, whether Auto-Reload and multi-material tool changes were in use, and a short sanitized exception excerpt from an existing incident. Disabling Auto-Reload was a negative control in the model; it is not a validated hardware fix. Do not induce a runout or other fault on a live printer to reproduce the exception.

See [QIDI Box research](README.md), [host extension feasibility](../reverse-engineering/phase4-patchability.md), and [safe reporting](../../SECURITY.md). No proprietary modules, source reconstructions, addresses, private logs, identifying data or recovery scripts are distributed.
