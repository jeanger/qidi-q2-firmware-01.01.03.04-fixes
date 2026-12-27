# q2-observe — experimental read-only Q2 diagnostics

A small standalone Rust program for investigating the stock QIDI Q2 host. It
does not replace Klipper, Moonraker, the touchscreen, RFID, or MCU firmware. It
does not talk to the printer API, issue G-code, write printer configuration,
activate swap, or install a service. There are no external Cargo dependencies.

## What it observes

| Mode | Output | Related investigation |
|---|---|---|
| `memory` | Linux MemAvailable, total RAM, swap and unreclaimable slab; a bounded process-name/RSS/swap summary | [F16](../../docs/16-zram.md) |
| `variables PATH` | Sampled file identity, size and timestamps; disappearance and reappearance | [F12 and native writers](../../docs/qidibox/persistence-and-concurrency.md) |

The memory mode starts a pressure event at or below 20% available RAM, or on a drop
of at least 12.5% of total RAM between samples when available RAM falls below
one third. A further 10%-of-total drop produces another snapshot; recovery
requires three samples at or above 25%. These are diagnostic heuristics chosen
for initial investigation, not measured Q2 limits or real-time guarantees.
The interval changes how much time a "drop between samples" represents.

One-shot memory mode always takes a process summary. Continuous memory mode
takes a process summary only at pressure onset or a further threshold drop.
The scan considers up to 1024 numeric process directories, reads at most
32 KiB per process status and prints up to eight groups by process name.
It does not retain a process baseline, so it identifies large consumers, not
necessarily the process that caused a drop. RSS can double-count shared pages;
unreadable processes, kernel threads, races and a truncated scan may make the
summary incomplete. Missing optional memory fields remain unknown. No command
lines or environment variables are read.

Variables mode observes metadata only, using the explicit path supplied by the
operator. It does not open or parse the configuration file. A smaller file
with the same identity is a useful candidate for a closer F12 investigation,
but not proof of data corruption. A changed identity does not prove a durable
or atomic replacement. Metadata changes can result from normal writes,
permission changes or other harmless activity. Very short-lived changes,
same-metadata edits, writers, stale snapshots and semantic lost updates are
not established by polling. Symlinks and other nonregular files are reported
as unavailable rather than followed at the final path component.

## Build and validate on a development computer

Linux, Rust 1.85.1 or later. Do not install a toolchain on the printer.

```sh
cd experimental/q2-observe
cargo test --locked --offline
cargo build --release --locked --offline
./target/release/q2-observe --help
./target/release/q2-observe memory
```

For the Q2's AArch64 Debian host, a static musl build can be linked using
Rust's bundled LLD, without using the printer's glibc or installing a compiler
on it. This command successfully cross-compiled in the development environment
with Rust 1.85.1:

```sh
rustup target add aarch64-unknown-linux-musl --toolchain 1.85.1
RUSTFLAGS="-C linker=rust-lld -C linker-flavor=ld.lld" \
  cargo +1.85.1 build --release --locked --offline --target aarch64-unknown-linux-musl
file target/aarch64-unknown-linux-musl/release/q2-observe
readelf -h -l target/aarch64-unknown-linux-musl/release/q2-observe
sha256sum target/aarch64-unknown-linux-musl/release/q2-observe
```

Check the ELF architecture and absence of an interpreter for a static build;
record the toolchain and hash. The initial local cross-build was verified as a
statically linked AArch64 ELF. The initial build was not executed under ARM64 emulation or on
the printer. The later [ARM64 validation checkpoint](../arm64-validation-2026-12-27.md)
records successful guest execution and a subsequent native cold/idle trial
on one reference Q2. No precompiled artifact is included.

## Optional supervised use (initial cold/idle Q2 validation)

After offline validation of the matching binary, transfer only the binary into
a user-owned temporary location. Start with a cooled, idle printer and check
CPU/RAM overhead before considering any observation during normal operation.
Use a normal unprivileged user. No root, service installation or changes to a
printer file are necessary. Stop if the program causes unexpected load.

```sh
./q2-observe memory
./q2-observe memory --samples 30 --interval 2
# Resolve the actual [save_variables] filename from the active configuration
# first. Use the actual path in place of the example below.
./q2-observe variables /path/to/actual/variables.cfg --samples 30 --interval 2
```

Default is a single sample. `--samples 0` runs until interrupted (Ctrl-C);
intervals are 2–60 seconds. Output is stdout only; no files are created by the
program. Continuous memory output can grow indefinitely if redirected; prefer
a bounded run and capture on a separate computer. Timestamps are Unix seconds
from the system clock; clock adjustments can affect log correlation. Do not
intentionally exhaust memory, trigger unsafe motion, or interrupt power to
test these tools.

## Validation and next steps

The initial source was compiled and tested on an x86-64 Linux development
environment with Rust 1.85.1, with seven passing unit/fixture tests, including a real temporary-file
replace/shrink test, and a read-only smoke run. Clippy passed with warnings
treated as errors. The local static AArch64 cross-build also succeeded. This demonstrates host-side behavior, not Q2
timing, hardware safety, or compatibility. On 27 December 2026 the operator
repeated the build and tests and ran the binary successfully under QEMU,
including a guest file-transition fixture and one-shot metadata checkpoints
in the isolated original-host F12 lifecycle. See the [recorded results](../arm64-validation-2026-12-27.md).
Later that day the operator verified the identical binary's SHA-256 on one
reference Q2, ran it unprivileged from a temporary directory after the
cold/idle preflight, and completed one-shot memory, short continuous memory
and real saved-variable metadata observations. The one-shot shell timing was
27 ms; during the continuous memory run smaps_rollup reported 468 KiB RSS,
460 KiB PSS and one thread (thread count from /proc/status). The bounded
variables run reported its initial metadata only. See the [physical Q2 test
results](../arm64-validation-2026-12-27.md#physical-q2-supervised-coldidle-q2-observe-trial).
No service was installed or printer configuration changed. Peak overhead,
pressure events under load, writer concurrency and operation during printing
remain unvalidated.

The persistence work does not replace the existing F12 patch or coordinate
the remaining native writers. Further research should correlate observed
metadata changes with the original host's calls under the established
[isolated ARM64 lab](../../docs/qidibox/offline-test-environment.md).

For power-loss recovery, compare G-code position, actual commanded toolhead
position (especially after pause/park), progress, extrusion mode, speed
factors, heater setpoints, and record completeness in the existing offline
lab. Investigate whether a full state update has consistent commit semantics
before proposing a patch. Never force a power failure on the printer as a test.
No PLR behavior or MCU firmware is changed here.
