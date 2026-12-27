# Testing methodology and evidence boundaries

This module was investigated in a local host-side laboratory, rather than by
provoking faults on the live machine. The established reference environment is
documented in [offline-test-environment.md](../../docs/qidibox/offline-test-environment.md),
including the public `tools/qidi-lab/host_boot.py` helper. The separate MCU
emulation research is not the same test and is not required for the pure Rust
core.

## Three different test levels

| Level | What it exercises | What it cannot establish |
|---|---|---|
| Rust unit tests | Decoder boundaries, malformed/short input, matching and mismatched tags, timeout boundaries, repeated starts and outdated session events | Real Klipper imports, device communication or physical behavior |
| Python/ARM64 host emulation | Actual AArch64 host modules, Python binding, Klipper reactor and G-code mutex with synthetic MCU responses and file output | Real-time guarantees, hardware timing, electrical behavior, actual filament movement |
| Supervised real-device operation | Actual host, MCU, RFID readers and transport | Comprehensive safety or compatibility across other devices and every failure path |

The included checks are source-level Rust tests, including boundary checks and
a synthetic panic-handling test for the Python feature. They can be run on a
separate development computer (not the printer):

```sh
cargo test --locked
cargo test --locked --features python
```

The Python-feature tests need a suitable Python development environment and
the dependency/toolchain prerequisites. These are instructions for a future
reproduction; publication itself did not rerun them or produce new test
results.

## Host-side emulation

```mermaid
flowchart TD
  A[Local Linux or WSL2 x86-64] --> B[Isolated Bubblewrap process]
  B --> C[QEMU AArch64 userspace]
  C --> D[Debian 11 / Python 3.9]
  D --> E[Private matching Klipper host copies]
  E --> F[Synthetic MCU responses and file output]
  E --> G[Original vs replacement comparison]
```

This does not simulate the entire printer or its MCU firmware. QEMU executes
ARM64 user-space instructions while Klipper uses file input/output and
reviewed synthetic sensor/MCU responses. The private authorized original
modules, exact configuration and matching protocol dictionaries are supplied
locally by the operator. They are **not** included in this repository. Follow
the linked lab guide for environment setup, namespace isolation, read-only
input mounts, RAM-backed writable paths and readiness checks. Do not map host
devices, the actual printer, private host directories, network or credentials
into the test environment. Keep the two host trees separate and use fresh
temporary state in every run.

The previous comparison used the same reference baseline, synthetic motion
model, event sequence and expected results with the original implementation
and the experimental Rust/Python variant. The meaningful comparison intercepts
the shared MCU query interface in both implementations. The selected reply
must derive from an independent modeled physical state, not the module's
internal current-slot variable. Otherwise the fixture can accidentally favor
one implementation or test only its own assumptions.

Check query counts, slot attribution, material/color writes, timeouts,
unexpected storage writes, explicit errors and host readiness. Include
sequential reads, overlapping starts on a shared reader, both tag-present
and tag-absent cases, late replies after stop/restart, mismatched and malformed
replies. Inspect explicit assertion results, not just process exit codes.
A previously attempted mock at an internal original-only attribute was
invalid as a comparison and was excluded from the recorded results.

## Previously recorded comparison

The reported 25–26 December 2026 paired synthetic runs used the original
Klipper reactor and G-code mutex. The [research checkpoint](../../docs/qidibox/research-checkpoint-2026-12-26.md)
records the following historical results:

| Simulated tags | Original | Experimental variant |
|---|---|---|
| Both valid | Pass | Pass |
| Only 1A valid | Pass | Pass |
| Only 1B valid | Timeout attributed to 1B instead of 1A | Pass |
| Neither valid | Both timeouts attributed to 1B | Pass |

Material and color matched the modeled expectations in all eight runs, and
missing tags retained the previous values. The reported difference concerns
timeout attribution in the tested model, not proof of incorrect material
assignment by the original implementation. The fixture's mapping of modeled
feed movement to a slot remains an assumption. These historical comparisons
are not asserted as a newly rerun test of the exact published artifact.

## 2026-12-27 regression and device installation observation

The operator reported that the exact updated Python adapter passed 16 adapter
tests and 19 black-box tests in an isolated ARM64 laboratory. The fix scopes
cleanup after a failed MCU query to the affected reading and preserves the
original exception even if cleanup itself raises. The Rust binary was not
rebuilt. The published adapter is identified by the SHA-256 in SHA256SUMS.
These reported tests were not rerun for this publication.

On one reference Q2, the updated adapter was verified against that hash and
installed while cold and idle, leaving the matching native library unchanged.
Klipper reached ready, and the replacement native library was mapped in the
new process. For approximately 60 seconds of logged cold idle operation, all
three MCU retransmission counters remained unchanged and invalid-byte counters
were zero. No RFID fault was deliberately triggered. No assertion is made about
physical RFID error handling, print completion, tool changes or unloads.

The separate RE051 alias module reported `untested module version: box_rfid`
and remained inactive because the prior adapter was the allowlisted version.
The guard was not modified.

## Limits

QEMU does not reproduce printer CPU load, real scheduling latency, USB/SPI
errors, electrical faults, mechanical motion or RFID antenna coupling. File-mode
startup and a synthetic ready marker are not actual machine readiness. Do not
derive safe motion, heating, feed, or recovery decisions from the model. The
private hardware trial previously failed during print start; later loading and
startup observations do not prove a completed print or that the failure is
resolved. See the historical record for the evidence and its limits.

Keep precise source and artifact identities, host and guest versions,
configuration/firmware revisions, fixture assumptions, omissions, errors and
results. Do not distribute proprietary code, private inputs or raw logs.
Report results using the repository's existing device-report template with
sanitized evidence. Do not deliberately introduce physical faults just to
complete a test matrix.
