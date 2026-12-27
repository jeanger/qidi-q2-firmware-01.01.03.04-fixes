# ARM64 validation checkpoint — 27 December 2026

**Offline research only.** Operator-reported execution on the existing x86-64
WSL/QEMU lab, not a physical Q2 test. The tested public source revision was
`76dc8cf0b988ea63dbb7f76c4f943bf2859536de` on
`experimental-rust-diagnostics`. See the [lab setup](../docs/qidibox/offline-test-environment.md)
for the private input provenance, isolation model and file-mode limitations.

## Builds and guest execution

Rust 1.85.1 (`4eb161250`), Cargo 1.85.1, x86-64 Linux host; target
`aarch64-unknown-linux-musl`, bundled LLD, Debian 11.11 ARM64 guest with
Python 3.9.2. The operator ran locked dependency fetches, offline unit tests,
Clippy with warnings denied, and release cross-builds. Both resulting ELF
executables were reported as statically linked AArch64 and printed their
usage under QEMU. The actual binaries and private lab inputs are not published.

| Component | x86-64 tests | Clippy | Static build and QEMU usage | ARM64 functional run |
|---|---:|---|---|---|
| [q2-observe](q2-observe/README.md) | 7/7 | Passed | Passed | File metadata and WSL memory mode |
| [q2-state](q2-state/README.md) | 16/16 (13 library + 2 CLI + 1 replay) | Passed | Passed | Public synthetic trace in Debian guest |

SHA-256 of the specific operator-built binaries (not distributed releases or
a reproducibility guarantee):

- `q2-observe`: `c53281bd99349c82a4f4cac26ebd2fe29d0f09c9f81f7e6b1dc4bcffda189c5f`
- `q2-state`: `2b5f01269ef2387b62050ccfd520a4fd30255a6ac5f7120017bd92127f394be1`

The one-shot memory observation ran under QEMU outside the guest chroot to read
the WSL host's /proc. It demonstrates parsing and process summarization, not
Q2 memory consumption, real-time overhead, or pressure recovery on its 512 MB
class host. Trusted project binaries were run in a plain guest chroot for
standalone smoke tests; original vendor modules were executed only in the
separately isolated Bubblewrap runner.

## Standalone ARM64 functional checks

The public `q2-state` synthetic trace produced the expected eight records:

| Fixture rows | Observed result |
|---|---|
| 1 | Normal printing snapshot, no finding |
| 2–4 | `printing_sync_candidate`; streak 1, 2, 3, then repeated |
| 5 | Busy/toolchange context; candidate suppressed |
| 6 | Quiescent again; new streak of 1 |
| 7 | Capture gap, not a state assertion |
| 8 | `retained_unload_context` for the synthetic slot |

These are fixture results, not detections in a real print. The F19 finding
concerns commanded extrusion and logical synchronization, not measured filament
travel. The F22 finding concerns retained state, not the physical hub fault.

In a separate guest temporary-file test, the ARM64 `q2-observe variables`
binary was sampled nine times at two-second intervals. The operator created a
45-byte synthetic file, shortened it in place to two bytes, replaced it with a
25-byte file by rename, removed it, then recreated it. Actual reported events:

`initial` → `same_identity_shrank` → `identity_changed` → `missing` →
`file_present`. The recreated file reused the original inode; the missing
observation still correctly separated the two lifetimes.

## F12: original host lifecycle with independent metadata observations

The operator made a separate private copy of the previously validated full
host lab (reference Q2 SoC package 01.01.03.04 NA, one V1 USB QIDI Box, earlier
F12 Python change installed). The existing **private, offline-only**
F12-Box wrapper/lifecycle probe was instrumented with one-shot calls to the
ARM64 `q2-observe` binary before and after the Box write, after the normal
Klipper `SAVE_VARIABLE` command, and before and after a synthetic native Box
write following wrapper removal. The original lab copy and real printer were
not changed. No private probe, vendor code, raw logs, or configuration is
included here.

Isolation preflight returned `LAB_SELFTEST_OK`. The private runner used
Bubblewrap (read-only host and test inputs, separate namespaces, dropped
capabilities, temporary guest /home, /tmp and /out) with the existing QEMU
file-mode setup and synthetic MCU responses. An existing nonfatal missing
`git` version-query message was present. All three Klipper stages reached ready;
the probe reported `F12_FULL_RESTART_PERSISTENCE_OK`,
`F12_FULL_REMOVAL_OK` and `F12_FULL_LIFECYCLE_COMPLETE (offline only)`.
The process exited 0. Both candidate stages reported one redirected write and
zero errors.

| Stage / path | Inode before → after | Bytes before → after | Immediate observation |
|---|---:|---:|---|
| Startup: Box with private F12 wrapper | 13 → 52 | 1958 → 1978 | File identity changed |
| Startup: F12 Python SAVE_VARIABLE | 52 → 53 | 1978 → 1997 | File identity changed |
| Internal restart: Box with wrapper | 53 → 55 | 1997 → 1997 | File identity changed even at equal size |
| Internal restart: F12 Python SAVE_VARIABLE | 55 → 56 | 1997 → 1997 | File identity changed |
| After removing wrapper: original native Box method | 56 → 56 | 1997 → 1964 | Same inode, file shrank by 33 bytes |

Each one-shot invocation labels its own observation `initial`; the
before/after comparisons above are a comparison of the actual reported
metadata, not a claim that the polling process classified those lifecycle
transitions itself. In the last stage the restored original method was
explicitly invoked with a synthetic value. The original lifecycle assertions
verified restoration of the class method; the added metadata probe did not
itself compare semantic disk/cache contents after that extra native write.

The changed identities are consistent with the previously reviewed F12
replacement path. The native write retaining the inode with a smaller file
independently corroborates the [reviewed native in-place write path](../docs/qidibox/persistence-and-concurrency.md).
The 33-byte decrease does **not** by itself establish which content was
removed or that variables were lost. The earlier separate-section tests remain
separate evidence. A replacement observation is not proof of atomicity under
all schedules or of crash durability.

The private wrapper reported maxima of 47.68 ms and 47.19 ms in the two
candidate stages. These are emulated RAM-backed observations, not Q2 eMMC
latency, worst-case timing or a performance comparison. The extra subprocess
checkpoints perturb execution timing.

## Remaining work

- Compare disk, cached variables and live logical state at explicit writer
  checkpoints, including stale snapshots, error paths and negative controls.
- Establish reachable interleavings under the original reactor and command
  serialization; a deliberately scheduled lost update is not evidence that
  it occurs on real hardware. A shared atomic replacement mechanism alone
  does not establish transaction isolation.
- Replay real, sanitized full-status captures when available; the current
  F19/F22 analyzer results are synthetic only. RE-051 remains a separate
  original-host lifecycle investigation.
- Physical Q2 execution, resource overhead, durability, actual writer
  concurrency, reliable filament movement and print-quality effects remain
  unvalidated for these tools. No new firmware fix, installation, service,
  printer command, or hardware trial is authorized by this report.
