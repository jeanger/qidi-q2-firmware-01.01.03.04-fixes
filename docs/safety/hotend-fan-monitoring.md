# Hotend fan monitoring — RE-001

**Potential physical-safety defect; private vendor review recommended. No hardware reproduction, patch or certified remedy.** The assessed tree comes from one modified Q2 on the package in the [baseline](../baseline.md).

The private research report identified a fan-speed watchdog lifecycle issue in the host-side fan and heater-fan logic. Its offline simulation of the original Python code with a mock reactor detected a simulated loss of RPM in one case but did not re-establish effective monitoring across another ordinary heater/fan lifecycle transition. Review of the supplied source differences supports that concern. The simulation has not been independently rerun here.

This concerns the reported RPM-supervision path, not proof that all thermal protection fails or that a fire or loss of cooling has occurred. Applicability depends on the loaded source, tachometer configuration and other hardware/firmware safeguards. A successful monitored print with normal RPM does not validate the watchdog across transitions.

Next steps: privately confirm the exact installed fan/heater-fan source and configured tachometer, compare the state transitions in an isolated offline regression test, and report a sanitized safety concern through the vendor's support/security channels. The detailed fault-trigger procedure and private artifacts are not published. See [SECURITY.md](../../SECURITY.md).

Do not intentionally stop or obstruct the fan, bypass supervision, change thresholds or attempt a hot hardware fault test. If cooling is abnormal or safe operation uncertain, stop printing, allow normal cooling, and seek qualified/vendor assistance. Avoid unattended operation. No workaround is certified here; no change has been installed.
