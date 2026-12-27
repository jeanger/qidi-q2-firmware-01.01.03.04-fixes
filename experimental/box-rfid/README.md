# Experimental QIDI Box RFID host module — 0.1.0

This is a small, independent research implementation of the RFID host component
for the QIDI Q2. It was developed from observations of the existing module's
behavior and its interaction with Klipper, with the aim of understanding and
improving individual components without replacing the printer's firmware.

The motivation is to help document problems in the original software and
encourage their correction by the manufacturer. This is not a new firmware
distribution or a general-purpose RFID system.

**Experimental research snapshot, not a deployment recommendation.** The
reference configuration is one modified Q2 with SoC package 01.01.03.04 (NA) and
one V1 USB QIDI Box running application 02.03.01.13. Other hardware, firmware
releases and configurations are not established as compatible. The earlier
failed print-start trial and successful file-level rollback remain part of the
[research record](../../docs/qidibox/research-checkpoint-2026-12-26.md).
Later startup and partial-operation observations do not establish that the
earlier failure has been resolved. A complete print, tool change, unload and
controlled real-tag comparison have not been established for this snapshot.

## 2026-12-27 adapter regression fix

The adapter now cleans up only the affected RFID reading session when an MCU
query raises, including when a newer reading starts while a query is pending.
The original exception is propagated; a cleanup error is logged rather than
replacing it. The Rust executable artifact is unchanged. The reported isolated
ARM64 laboratory results were 16 adapter tests and 19 black-box tests passed.

The exact updated adapter was installed on the reference Q2 on 27 December.
Klipper returned to `ready`, the unchanged Rust library was mapped into the
new process, and the reported MCU counters were stable during approximately
60 seconds of cold idle observation. This is a startup/integration observation,
not a real-hardware verification of the regression path. No fault was induced,
and no print, tool change or RFID functional trial was performed.

A separately installed RE051 alias module refused activation because its
allowlist still identifies the previous adapter hash. This was observed and
left unchanged. Do not bypass its version check. See [validation](EMULATION.md)
and [installation limits](INSTALL.md).

## Architecture

```mermaid
flowchart LR
  A[Existing Klipper host] <--> B[Python adapter]
  B <--> C[Rust core via PyO3]
  B <--> D[Existing Box MCU]
  B --> E[Existing material and color storage]
```

- `src/decode.rs`: decoding the observed tag layouts, checking boundaries.
- `src/session.rs`: per-reader state machine, explicit time input, polling,
  timeout, matching reads and session IDs to reject outdated events.
- `src/python.rs`: Python bindings and conversion of Rust panics into an ordinary
  Python error at this binding boundary.
- `so/box_rfid.py`: Klipper adapter for the existing SPI command interface,
  reactor timers, reporting and material/color persistence. Existing host legacy
  mapping tables are accessed by reference, not distributed here.
- `so/box_rfid_core.abi3.so`: supplied AArch64 Linux shared object. The source
  configures PyO3's Python 3.9 stable ABI. This binary is the artifact supplied
  with the source snapshot; it has not been rebuilt or independently matched
  to the source during publication. It is not QIDI MCU firmware.

The separation allows the Rust state machine to be exercised with synthetic
inputs and virtual timestamps, without calling a reader or moving filament.
Session IDs are intended to prevent a delayed result from being assigned to a
later reading; they are not a guarantee of correct MCU behavior or physical
slot attribution. The adapter still depends on the existing vendor host
interfaces and shares their timing and persistence constraints. This module
does not measure physical filament travel, fix hub sensors, repair F19/F22,
or provide tag writing or additional vendor tag formats.

## Read before use

- [Installation and rollback](INSTALL.md) — manual, experimental procedure and
  compatibility gates.
- [Emulation and validation](EMULATION.md) — reproducible environment, test
  design, previously recorded results and limits.
- [SHA256SUMS](SHA256SUMS) — identities of the supplied files.
- [Third-party notices](THIRD_PARTY.md) and [repository licensing](../../LICENSING.md).

The original source and supplied binary are published as a research snapshot.
Code comments may refer to local development notes not included in this
publication. No vendor firmware image, vendor module, device backup, private
fixture or raw device log is included. The historical research does not certify
that the present artifact is identical to every earlier candidate. No new build or test run was performed for this publication; the dated laboratory
and hardware observations above were reported by the operator.

Contributions and reproducible, sanitized observations are welcome. Never
deliberately induce hardware faults, bypass filament or thermal protections or
run unvalidated changes on a working printer simply to reproduce a result.
