# Heater verification and related safety review

The broader research pass identified configuration-dependent questions about thermal supervision (RE-015 to RE-017) and homing plausibility/retries (RE-014). These are source-review candidates, not observed physical failures. The source archive lacks the active printer configuration and MCU implementation needed to establish applicability.

- RE-015: possible concurrency problem at the heater/toolhead boundary; no race has been reproduced.
- RE-016: chamber-heating gating and its supervision may use inconsistent states in some configurations.
- RE-017: investigate whether conditional heater verification changes the expected protection in the actual configuration.
- RE-014: assess probe-specific homing behavior and safety assumptions with the vendor; no induced probe failure.

Review active read-only configuration against exact source, applicable vendor documentation and upstream behavior. Test state logic using isolated mocks without heating or movement. Preserve every thermal, probing and MCU safeguard. Do not configure or change thresholds to demonstrate these concerns. Report credible physical hazards privately following [SECURITY.md](../../SECURITY.md); public notes intentionally omit fault-trigger and protection-bypass details.

No printer changes, hardware fault tests or claims of a product-wide safety defect. See [RE-001 fan monitoring](hotend-fan-monitoring.md) and the [research register](../reverse-engineering/findings.md).
