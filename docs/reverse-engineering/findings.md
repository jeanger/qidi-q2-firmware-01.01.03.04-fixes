# Firmware research register — 24 December 2026

This register covers the entire supplied Q2 Klipper host tree, not only the Box. RE identifiers refer to the second AI-assisted research pass; they are not new F-series patches or confirmed product-wide defects. The source archive was taken from the modified [baseline](../baseline.md). The underlying private report contains 26 findings; this is a new, sanitized summary, not a publication of its binary excerpts or source diffs.

**Update:** see [25 December research update](research-update-2026-12-25.md) for later offline results and corrections. The table below is the original 26-entry register with targeted corrections, not the complete current private register.

Evidence: **S** = reported source inspection; **B** = reported static binary analysis; **O** = reported offline Python simulation; **D** = existing device observation; **I** = inventory/comparison. A candidate is explicitly marked where the consequence or reachability is unverified. These labels describe evidence in the report, not independent replication by this repository. Selected material was reviewed for consistency; no new tests were run on the printer, and most findings still need independent verification against exact originals.

| ID | Area / reported finding | Evidence and limits |
|---|---|---|
| RE-001 | Hotend fan RPM supervision lifecycle | S/O; potential safety defect, no device fault test. [Safety review](../safety/hotend-fan-monitoring.md). |
| RE-002 | Stale persistent loaded-slot marker after failed unload | B/D/O; later offline tests show a normal load with an empty hub can overwrite it; not an unconditional deadlock. Corrected third-pass test results fit the inlet opening during unloading, not a spool end during printing. |
| RE-003 | Withdrawn: unload failure despite an empty-hub indication | O; the V1 error log inverts the API sensor value. Both samples indicated filament detected. |
| RE-004 | Empty string passes slot-name check and leads to invalid lookup | B/D; separately inspected and observed after the withdrawn F22 reset. |
| RE-005 | Interrupted buffer compensation may leave feed scaling active | B/O; mechanism reported; excluded for the specific F19 silent-loss job by historical restart evidence. |
| RE-006 | V1 adapter lacks the identified V2 empty-print detector; Hall/photo API placeholders | B/D; variant-specific; other safeguards not exhaustively assessed. |
| RE-007 | Buffer transition can be ignored during a gated phase | B; effect in normal jobs unknown; enabling monitoring may re-evaluate state. |
| RE-008 | Small-extrusion filter can discard corresponding XY moves | S/O; tied to a specific print-feature path; no hardware reproduction. |
| RE-009 | Extrusion-filter state may survive cancel/end | S; reachability in actual start/end macros unverified. |
| RE-010 | Normal movement path submits an additional zero-length move | S/O; no doubled physical move shown; performance impact unmeasured. |
| RE-011 | Unknown G-code reporting suppressed | S; diagnostic visibility concern, possible intentional compatibility behavior. |
| RE-012 | Increased communication tolerance / synchronization timeout | S; effect on real disconnect and homing behavior inferred, not measured. |
| RE-013 | MCU configuration failure path restarts then continues | S; downstream effects not reproduced. |
| RE-014 | Homing retry and plausibility-check changes | S; candidate, physical impact depends on probe and configuration; private safety review needed. |
| RE-015 | Heater/toolhead access across receive and reactor threads | S; concurrency candidate, no race reproduced. |
| RE-016 | Chamber-heater gating and supervision may disagree | S; configuration-dependent candidate. |
| RE-017 | Conditional heater-verification behavior | S; safety candidate, active settings unknown. [Safety review](../safety/heater-verification.md). |
| RE-018 | MAX6675 temperature conversion factor changed | S; no evidence this model uses that sensor. |
| RE-019 | Power-loss recovery does not explicitly identify the intended cached print | S; effect depends on cache management; no power-loss test. |
| RE-020 | Potential bounds error in a Box protocol encoder | B; call path may be unused. |
| RE-021 | Increased TMC communication error tolerance | S; distinct from driver fault-bit handling, practical impact unknown. |
| RE-022 | Same-name native extensions and Python sources | I/S; normal import precedence may shadow Python; behavior not fully compared. |
| RE-023 | Legacy feeder dependencies/config paths may not be usable | S/I; reachability and path aliases not established. |
| RE-024 | Apparently unused legacy Box endstop flag | B; no active setter found in supplied modules; external callers not excluded. |
| RE-025 | MCU source absent from captured host tree | I; does not establish whether source is available elsewhere. |
| RE-026 | D-Bus connection failure can leave a disconnected socket in use | S; startup/runtime failure candidate, configured usage and service ordering matter. |

## Fourth-pass additions (25 December 2026)

The expanded private host register contains 49 entries in total; [fourth-pass research](phase4-patchability.md) summarizes RE-045–049 and extension feasibility. The initial 26-entry table above remains historical rather than a full public defect list. The [V1 state model](../qidibox/v1-state-model.md) documents updated sensor/state semantics and the F22 startup evidence. Safety-sensitive implementation details and experimental patches remain private.

## Persistence follow-up (25 December 2026)

[Native writer and concurrency research](../qidibox/persistence-and-concurrency.md) adds evidence to F12 and the existing F22/RE-002/RE-004 investigation. Two native Box writers bypass the atomic Python update path. The exact F12 reader accepted incomplete synthetic settings and a modeled stale-snapshot writer lost a committed update. Actual concurrency and historical device attribution remain unproven. No new RE identifier is assigned here.

## Selected fifth-pass follow-up (25 December 2026)

[RE-051 — Auto-Reload and tool-change shutdown](../qidibox/re051-auto-reload-tool-change.md) was repeated in the operator's local ARM64 host lab. Four modeled original-module cases shut down with the same missing-attribute exception; the isolated experiment avoided the exception in all four, and normal-operation comparisons and lifecycle cleanup passed within the model. This is a selected private research identifier, not a complete fifth-pass register or a new F-series release. No physical reproduction, installable correction or product-wide claim.

## 26 December checkpoint

[Consolidated Box research](../qidibox/research-checkpoint-2026-12-26.md) records the reported event-overlap suite, the separate operator-run RE-051 and F12 lab checkpoints, and the failed RFID prototype hardware trial and verified original-module rollback. The private register and experimental sources remain unpublished; the reported counts are not independently validated hardware defects.

## Next steps

1. Privately verify and report thermal and homing safety concerns following [SECURITY.md](../../SECURITY.md). No deliberate fault induction.
2. Confirm active configuration and control paths for F22/F19 with read-only queries and selected, sanitized historical evidence. See [Box findings](../qidibox/README.md).
3. Reproduce motion and host-control observations with isolated synthetic fixtures; measure before attributing print artifacts or performance problems.
4. Expand static coverage of probe, load-cell, chamber, closed-loop motor and motion-calibration native modules.
5. Establish host/MCU interfaces and compare upstream fixes individually; no wholesale migration or firmware flashing.

No new patch, recovery sequence, source redistribution or safety certification. Publication of a candidate does not mean it is a confirmed issue on stock firmware.
