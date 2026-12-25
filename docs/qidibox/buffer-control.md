# Box buffer control — F19 research questions

**Investigation only.** See the [F19 incident and monitored comparison](../19-box-sync.md) for actual observations and limitations.

The tested Q2 config exposes a buffer input and four Box stepper channels. Existing symbol inspection identifies buffer callbacks, response timers and synchronization-related functions. These names and mapped objects establish targets for further inspection, not a full control algorithm.

## Update — 25 December 2026

See the [new research summary](../reverse-engineering/research-update-2026-12-25.md) for the later offline results. Historical restart evidence excludes RE-005 and RE-028 for the original silent-loss job. V1 Hall/photo fields are reported as placeholders, and RE-039 is a newly identified candidate for unintended global feed-control state changes. RE-040 and RE-041 describe restoration of a different configured feed scaling and startup purge correlation, respectively. No hardware reproduction or validated fix is reported. The earlier analysis below is retained for context.

## Follow-up static research

RE-005 reports a V1 buffer response timer exit that can leave a temporary feed-scaling adjustment active when compensation is interrupted. The reported default distances are 13.8 and 10.3 mm, giving a ratio of 13.8/10.3 ≈ 1.34 for commanded feed at the same requested extrusion. This is not a measurement of actual feed, and the known local configuration uses 13.6; overrides and active values must be checked. The report's macro comparison uses a public community configuration, not the actual complete installed PAUSE/RESUME macros. No pause was reported during the silent-loss print; other load/tool-change paths may restore the scaling. Causation for F19 is therefore unproven.

RE-006 reports that the dedicated empty-print detection found in the RS-485 BoxDevice path does not appear in the V1 adapter path. The V1 compatibility Hall/photo fields are reportedly initialized as constant placeholders; their zeros in the earlier monitoring capture should not be read as measurements of the physical buffer input. Confirm the active adapter and exact source/binary. Other detection mechanisms have not been exhaustively ruled out.

RE-007 reports that some buffer edges can be ignored during gated states; re-enabling monitoring can re-evaluate state. Timing and actual field relevance remain open.

These are results of the separate static analysis, with selected evidence reviewed but not fully independently repeated. [Full research register](../reverse-engineering/findings.md).

## Functional observation model

This diagram is an original diagnostic abstraction based on the F19 monitored print and the configured buffer input. Dashed connections indicate a possible relationship to investigate, not an independently established regulation algorithm or control law.

```mermaid
flowchart TD
    P[Print demand] --> E[Extruder commanded motion]
    P --> S[Box stepper reported enabled]
    E -. Physical transport not measured .-> F[Common filament path]
    S -. Physical transport not measured .-> F
    F -. Sensor relationship unresolved .-> B[Buffer input]
    B -. Possible feed correction .-> S
    F -. Check presence and physical extrusion .-> O[Operator observation]
```

A commanded move, a reported enabled state and a filament-present signal can coexist with poor or absent physical extrusion. The recorded successful print had both drives enabled and consistent slot reporting; its exposed buffer Hall/photo values did not establish the state of the PB0 input. This is why a conceptual feedback diagram alone cannot establish the cause of F19.

See [observable operation flows](operation-flows.md) for native Load/Unload queues and error history.

## Evidence needed

- Verify the relevant callback, timer and rotation-distance call sites directly in the exact original shared object.
- Resolve sensor polarity, units and the distinction between commanded and physical filament movement.
- Establish which controller/adapter is active on the tested hardware.
- Compare matching normal print conditions with Box versus external feed, as specified in F19; never induce a jam or bypass a sensor.

Do not change rotation distance, synchronization parameters, buffer monitoring, motor current or sensor behavior on the basis of these research notes. No new F19 patch or hardware validation accompanies this page.
