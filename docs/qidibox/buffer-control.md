# Box buffer control — F19 research questions

**Investigation only.** See the [F19 incident and monitored comparison](../19-box-sync.md) for actual observations and limitations.

The tested Q2 config exposes a buffer input and four Box stepper channels. Existing symbol inspection identifies buffer callbacks, response timers and synchronization-related functions. These names and mapped objects establish targets for further inspection, not a full control algorithm.

Private preliminary reconstruction suggests that rotation-distance adjustments, extrusion-position tracking and a response timer deserve closer investigation. Crucial arithmetic and branch conditions remain unresolved and have not yet been independently verified against the original binary. No relationship between those candidate mechanisms and the reported extrusion loss has been demonstrated.

## Evidence needed

- Verify the relevant callback, timer and rotation-distance call sites directly in the exact original shared object.
- Resolve sensor polarity, units and the distinction between commanded and physical filament movement.
- Establish which controller/adapter is active on the tested hardware.
- Compare matching normal print conditions with Box versus external feed, as specified in F19; never induce a jam or bypass a sensor.

Do not change rotation distance, synchronization parameters, buffer monitoring, motor current or sensor behavior on the basis of these research notes. No new F19 patch or hardware validation accompanies this page.
