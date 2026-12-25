# Fourth research pass — extension feasibility and offline validation

25 December 2026. **Documentation only; no new installable patch.** The fourth private research pass examined the V1 USB Box of the modified Q2, SoC package 01.01.03.04 (NA), with the reported Box application 02.03.01.13. It expands the preceding 44-entry host register to 49 research entries; neither count denotes independently confirmed product defects.

The archive reports execution of the original compiled host modules in an isolated synthetic environment, including a complete original Klipper working copy reaching ready with the captured configuration adapted for simulation. MCU message dictionaries were used; no hardware was attached, selected unrelated services were omitted, and MCU queries and physical filament motion were modeled. The original source inputs and runtime are not distributed. These results have not been independently repeated here.

## Can separate Python extensions be used?

The examined native Cython modules expose ordinary Python classes rather than opaque extension-class interfaces. The fourth pass reports successfully replacing methods and reading them back, subclassing selected classes, and observing wrapper calls from original code. This does not imply that a wrapper can alter every operation inside a method.

| Module | Reported method replacements | Scope of execution |
|---|---:|---|
| multi_color_controller | 173 | Selected controller operations in the sandbox and full-host model |
| box_stepper | 29 | Selected native operation paths in both models |
| box_extras | 89 | Selected native operation paths in both models |
| box_autofeed | 33 | Replacement tested; not active in the investigated configuration |
| box_detect | 8 | Replacement tested; import observed, no active object tested |

The three active modules account for 291 methods. Of these, 103 were entered in the dynamic scenarios, with 151 reported caller–callee pairs. The remaining 188 were not exercised in those scenarios. Static inspection did not identify direct dispatch bypassing the wrappers in the investigated build; that is not a universal guarantee across Cython builds, untested paths or other firmware versions.

## Lifecycle and isolation

- Some event handlers and command callbacks are bound when the original objects are created. An extension loaded later may not affect those already registered callbacks. The private test demonstrates the importance of initial configuration order.
- A Klipper RESTART can retain imported classes and wrapper changes within the process. Simply removing a configuration section does not necessarily restore the original methods; repeated restarts can also accumulate wrappers.
- The private drafts report tests of restoring original handlers at disconnect and reinstalling a single wrapper on restart. Clean removal was demonstrated in the synthetic host, not on the printer.
- Exact original module identity matters. The Box drafts report checking matching module hashes and remaining inactive on unexpected versions. No compatibility guarantee follows from a version string alone.
- A call that yields or waits can permit intervening state changes. Saving and restoring shared values around such a call caused two regressions in the first private buffer draft. The later offline iteration corrected those observed cases.

These are extension-design findings, not instructions for patching native modules or installing a new extension.

## Reported regression results

| Research draft | Original behavior | Private draft result | Important limitations |
|---|---|---|---|
| Hotend fan supervision lifecycle | Expected supervision in 3 of 8 synthetic scenarios | 8 of 8 | Safety-related details remain private pending review; no physical fault was induced |
| Box state validation | 57 internal errors among 300 combinations | 57 controlled command errors instead; 181 normal and 42 existing vendor outcomes unchanged | 20 startup failures remained outside scope; safe cancellation and heater handling must be verified |
| Box buffer guard, iteration 2 | 14 of 25 researcher-defined expectations met | 25 of 25 | Physical feed, actual reactor timing, long prints and other variants untested |

The study also reports reproducing the historical F22 secondary invalid-slot shutdown in the complete synthetic host and converting it to a controlled message without making persistent-state changes. These expectations are research test definitions, not a vendor specification. No draft is approved for deployment or included in this repository. Error conversion must not inadvertently remove shutdown protections. Additional safety-related timeout and motion decisions are reserved for private vendor coordination.

## Additional findings

| ID | Public description | Evidence / limitation |
|---|---|---|
| RE-045 | Host-mediated Box stop-signal handling | Configuration and static analysis clarify the V1 host/MCU boundary; no physical stop timing or incident attribution |
| RE-046 | Initialization reporting and ambiguous host status | Original-firmware emulation and historical startup observations; not a component-level diagnosis |
| RE-047 | A completed unload response can represent a no-operation flow | Reported original-module emulation; occurrence in the historical incident not established |
| RE-048 | Controller validation of requested versus loaded slot | Reported original-module emulation; no observed device incident |
| RE-049 | Additional load-sequence sensor-consistency concern | Reported original-module emulation; motion-related details retained privately |

The related [V1 state model](../qidibox/v1-state-model.md) and [F22 hub diagnosis](../qidibox/f22-hub-sensor-diagnostics.md) distinguish raw input, interpreted status and saved state. F19 remains a separate unresolved physical extrusion-loss incident; private software tests do not establish its cause.

No proprietary binaries, reconstructed source, raw device logs, private test outputs, personal/device identifiers or experimental patches accompany this publication. No alternative Box firmware, deployment procedure or physical fault test is proposed. See [SECURITY.md](../../SECURITY.md) for private handling of safety-sensitive findings.
