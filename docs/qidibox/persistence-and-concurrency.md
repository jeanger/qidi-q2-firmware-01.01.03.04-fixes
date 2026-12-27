# QIDI Box — persistence and concurrent state updates

25 December 2026. **Research follow-up; no new installable patch.** Scope: the Q2 SoC package 01.01.03.04 (NA), with the F12 Python change installed on the audit printer, and the examined original host Box modules. The specific active hardware configuration uses the V1 USB Box. Static findings in other adapters do not establish that those adapters run on this printer.

## Summary

The new inspection identifies direct saved-variable writers in native Box modules which bypass [F12](../../patches/variables/README.md). F12 improves its own Python update path and remains useful within that scope. It cannot provide transaction isolation or atomic replacement for all writers to the settings file.

This also opens a separate investigation into lost updates and task-state consistency. It does not establish a cause of the historical F22 hub-input fault.

## Optional observation tool

The experimental [q2-observe Rust helper](../../experimental/q2-observe/README.md) can sample the actual saved-variable file's size, identity and timestamps without reading its contents or writing to it. This is supplementary evidence only: polling cannot identify the writer, ensure completeness, or establish atomicity, durability or lost updates. No change to F12 or the native modules is included.

The [27 December ARM64 validation](../../experimental/arm64-validation-2026-12-27.md#f12-original-host-lifecycle-with-independent-metadata-observations)
adds one-shot metadata observations to the private full-host lifecycle test:
the F12 wrapper and Python path changed file identity, while the restored native
Box writer retained its inode and shortened the file. This corroborates the
reviewed in-place write path, not actual writer concurrency or semantic data loss.

## Evidence and scope

| Finding | Evidence | Limitation |
|---|---|---|
| F12 serializes its own read/update/replace/cache-refresh cycle, validates literals, syncs file and directory | Reviewed exact patched Python file (SHA-256 matches the F12 documentation) | The lock belongs to that instance; other writers need not honor it. Hardware crash durability remains untested. |
| Native `box_extras` and `box2base` save-variable methods open the existing settings file in write mode, write and close it, then request a reload | Independently checked exported AArch64 assembly and decoded string references | Static inspection identifies these paths; their live frequency and interaction are not measured. |
| Additional direct writer in `box485_multicolor` | Reported static analysis | Not independently checked in this follow-up; applicability to the V1 setup is unestablished. |
| Native writers prepare a replacement settings snapshot based on host variables | Export review and reported static analysis | The exact isolation of every writer and possible callers still require dynamic tracing. |
| Slot-name validation and failed task handling | Earlier original-module simulations and new static notes | Missing-slot failure is established separately from the original F22 incident. Full cleanup and exception coverage are incomplete. |

No original compiled modules, decompiled source, address listings, raw device files or private test artifacts are included here.

## Offline read-path verification

The actual `_reload_variables()` method from the matching F12-patched Python file was extracted unchanged for an isolated test with temporary synthetic files and mocked printer error handling. No printer connection or firmware execution was involved.

| Synthetic file condition | Observed reader result |
|---|---|
| Empty file | Accepted; empty variable dictionary |
| Complete section header with no entries | Accepted; empty variable dictionary |
| Syntactically valid partial set of entries | Accepted; only the supplied keys retained |
| Explicit empty string or None | Accepted as the corresponding Python literal; no slot-domain validation |
| Complete valid slot entry | Accepted |
| Missing literal value, truncated string, malformed section header | Rejected with a parse error; previous in-memory dictionary retained in the tested reload case |
| Valid numeric literal shortened to another valid value | Accepted |

A missing slot entry gives different defaults depending on the access path: the Python status attribute defaults to an empty string, while the inspected unload lookup uses the special slot marker `slot16`. These defaults are not interchangeable. Successful parsing alone establishes neither completeness nor physical consistency. A failed runtime reload and an initial startup failure also have different contexts.

Interrupted in-place replacement can therefore plausibly leave an accepted incomplete file, or an invalid file that triggers a load error. No actual power-loss incident or truncated device file has been established. A syntactically valid file can also legitimately contain few entries, so incompleteness cannot be inferred merely from file size.

## Lost-update model

An isolated test executed the actual F12 update method and modeled a second writer holding an earlier snapshot of the variables. F12 committed a new synthetic key. The modeled writer subsequently replaced the file contents using its earlier snapshot, after which the reload no longer contained that key.

```mermaid
sequenceDiagram
    participant A as Modeled native writer
    participant B as F12 Python writer
    participant D as Settings file
    A->>A: Capture earlier snapshot
    B->>D: Commit updated settings
    A->>D: Write older snapshot with its own change
    D-->>A: Reload settings; newer key lost
```

This is a demonstrated lost-update mechanism in a model of mixed writers. The native modules were not executed in this test, and the interleaving was deliberately modeled. Whether a reachable callback/thread schedule can produce it in the real host is open. An atomic replacement alone would not resolve stale snapshots or uncoordinated writers. File consistency, cache consistency and semantic validity are separate requirements.

## Relation to F22 and task state

The existing [F22 history](../22-box-unload-recovery.md) distinguishes the original unload failure from the subsequent shutdown after a withdrawn manual state edit. Earlier full-host simulation with original modules reproduced that secondary shutdown; the new notes further support the absence of slot-domain validation. The reported static writer inventory identifies ten candidate assignments to the loaded-slot marker, none of which explicitly writes an empty string or None. This is not an exhaustive guarantee: computed keys, other modules, macros and external clients have not all been dynamically traced.

The new notes also identify potential cleanup gaps on exception paths and retention of a target slot across a failed task. Intentional retention for retry must be distinguished from unexpected stale state. The earlier analysis did not test all possible task transitions, and no new hardware incident is attributed to these candidates.

The [hub-sensor evidence](f22-hub-sensor-diagnostics.md) still supports a persistent input-path problem in the historical F22 case. The new persistence mechanisms cannot by themselves explain the raw MCU input remaining low at repeated starts. Neither the old state edit nor any new reset is recommended.

## Next offline tests

1. Trace which original writers are actually invoked by the supported host configuration, and whether their inputs, cache refresh and file updates are coordinated. Include non-Box callers and distinguish inactive adapter code.
2. Compare the synthetic on-disk variables, cached dictionary, status attributes and task state after each operation. Cover complete/missing/invalid entries and distinguish failed startup from failed reload.
3. Exercise interruption and storage-error behavior using temporary files and mocked I/O. Verify that accepted incomplete data is detected without silently inventing physical slot state.
4. Schedule representative overlaps in the existing offline host harness. Establish which are reachable under the actual reactor, command serialization and worker-thread model; detect lost updates, stale cache and overwrites. Include negative controls.
5. Exercise retry, cancellation, exceptions and cleanup with simulated I/O, and check that all original safety protections remain intact. Distinguish an intended paused task from an orphaned task.

A future F12 extension could coordinate native and Python settings writes through a common validated transaction path, provided compatibility, exception behavior and cache refresh are preserved. No new installable extension was approved here. In the subsequent [offline lab session](offline-test-environment.md#6-recorded-native-f12-box-checkpoints-25-december-2026), a private offline-only candidate for `BoxExtras` passed a direct original-module comparison and a synthetic native Load flow. The full-Klipper baseline started without the candidate. A subsequent operator-run offline lifecycle probe with the candidate reached ready on all three stages, verified synthetic variable persistence across internal restart, and restored the original method after section removal from the RAM copy. Other native writers, actual concurrent writes, power-loss behavior and hardware validation remain open. The candidate itself is not distributed. All tests must remain offline; do not corrupt live settings, interrupt printer power, or induce hardware faults to reproduce these cases.

See [host extension research](../reverse-engineering/phase4-patchability.md), [V1 state model](v1-state-model.md), [F12 validation](../../patches/variables/README.md) and [SECURITY.md](../../SECURITY.md). This follow-up adds evidence to existing F12/F22 research without allocating a new RE number or claiming a new count of verified defects.
