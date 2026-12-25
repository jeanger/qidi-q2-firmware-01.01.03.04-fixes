# RE-051 — Auto-Reload and tool-change shutdown

25 December 2026. **Offline reproduction and experimental correction only. No installable patch or hardware validation.**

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

## Remaining work

- Inspect the additional call sites and look for a more narrowly scoped correction with exact version checks.
- Expand state and lifecycle assertions, including the remaining cancellation and physical-replacement model gaps. Independently validate the model assumptions.
- Preserve the original hardware protections and test separately against matching local versions. A simulated print completion cannot establish actual filament delivery, real motor timing, heater behavior or safe mechanical recovery.
- No deployment approval: there is no public patch or supported recovery sequence for RE-051. The existing [F22 investigation](f22-hub-sensor-diagnostics.md) should be resolved separately before any proposed on-printer Box change.

For diagnosis, record the installed versions, whether Auto-Reload and multi-material tool changes were in use, and a short sanitized exception excerpt from an existing incident. Disabling Auto-Reload was a negative control in the model; it is not a validated hardware fix. Do not induce a runout or other fault on a live printer to reproduce the exception.

See [QIDI Box research](README.md), [host extension feasibility](../reverse-engineering/phase4-patchability.md), and [safe reporting](../../SECURITY.md). No proprietary modules, source reconstructions, addresses, private logs, identifying data or recovery scripts are distributed.
