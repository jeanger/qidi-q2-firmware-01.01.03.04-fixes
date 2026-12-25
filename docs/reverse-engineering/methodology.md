# Firmware research methodology and evidence levels

The project uses offline analysis on private copies of the installed firmware. The repository publishes analytical descriptions, not executable vendor modules. This publication did not import or execute the originals. The private research archive, however, reports static inspection **and** execution of vendor modules in isolated emulators/synthetic environments in earlier and later passes. Those provenance distinctions are disclosed below; they do not authorize further execution. No safety mechanism is disabled.

## Evidence classes

| Level | What it establishes | What it does not establish |
|---|---|---|
| Device inventory / process mapping | Presence, byte size and mapping at capture | Source identity, execution or correctness |
| ELF and DWARF inspection | Architecture, symbols and available source-location information | Full original source or valid behavior |
| Disassembly and constant analysis | Specific verified branches, calls and constants | Complete state machine or hardware behavior |
| Offline execution of original functions | Observed responses and state under the particular synthetic fixture | Real peripherals, physical motion or exhaustive equivalence |
| Differential test | Agreement or difference between a reconstruction and original for tested inputs | Binary identity, untested cases or safe deployment |
| Reconstructed Python | An explanatory model or candidate representation | Original source, equivalent execution or safe deployment |
| Recompilation comparison | Similarities for the exact compared build and compiler conditions | Semantic equivalence without further verification |
| Supervised hardware observation | Observed behavior on that device under those conditions | General compatibility or safety certification |

## Initial Box reconstruction, 24 December 2026

Earlier project analysis confirmed AArch64 ELF/Cython symbols and debug information in relevant Box modules; see [F22](../qidibox/f22-unload-state-machine.md) for a specific independently inspected branch.

A separate AI-assisted offline reconstruction subsequently produced readable Python representations for all twelve Box shared objects. The reconstruction report identifies Cython 3.2.8 and Python 3.9 as the original build environment. That identification and its compiler comparison have not been independently repeated here.

Four modules (box485_buffer, box485_rack, box_rfid, box_protocol) were reported to have been recompiled and compared for strings, source-position tables and signatures. The report explicitly notes compiler differences and does not claim instruction-for-instruction equivalence. The other eight modules are drafts with unresolved statements, guessed branches and placeholder implementations. All twelve private Python files passed a syntax-only AST parse during a separate local review. That is not an import, execution, semantic verification or hardware test.

Neither the original vendor binaries nor reconstructed Python are part of this repository. Do not use any reconstructed code as a replacement module. No recovery procedure follows from a syntax check or a partial reconstruction.

## Second research pass and execution provenance

The separate research report discloses that its **preceding** Box reconstruction task executed the initialization code of twelve vendor Box modules in an isolated CPU emulator (reported no Python import, hardware or network access), before the prohibition on proprietary module execution was given. Constant tables from that task were reused in the second pass. They are not purely static evidence. The second pass reports no further proprietary execution; other binary analysis used static inspection. Two simulations executed ordinary Python source with offline fixtures, not the vendor shared objects. These simulation results have been reviewed in part, not independently rerun here.

The reported upstream comparison uses Git blob/history matching. See [upstream comparison](../upstream-comparison/README.md) and [findings register](findings.md). The private report gives stronger evidence for selected branches than for absence of a particular feature. Reconstruction similarity (strings, signatures and source-position tables) is not binary identity or proof of semantic equivalence. The four reported comparison-grade Box modules are not fully verified replacements.

## Later private research passes — reported 25 December 2026

The later archive expands and supersedes the earlier static-only account above for the newly reported work. It explicitly describes an offline test environment using AArch64 qemu-user, Python 3.9 and synthetic Klipper/MCU objects. It reports restricted namespaces, no network/physical devices, read-only original inputs, limits on resources and an isolation self-test. Separately, selected original MCU functions were examined in a CPU emulator. These are **reported** measures and results; isolation and test outcomes have not been independently repeated here. A prior restriction on executing proprietary modules remains part of the historical record; this description does not retroactively grant permission or recommend running the vendor binaries.

Reported execution coverage:

- All 22 Cython native extensions were imported and introspected in the private sandbox; this was not necessarily a complete operational initialization.
- Selected original V1 controller, Box core and stepper functions were executed under synthetic models to examine load/unload, buffer behavior and status.
- Other native modules were studied with varying depth, from constructor/interface tests to selected behavior. The [inventory](module-inventory.md) records the level per module.
- Four reconstructed Box modules were compared with the original functions in seeded differential tests. Observed return values, state, exceptions and synthetic callbacks were compared.

| Module | Reported differential comparisons | Reported outcome |
|---|---:|---|
| `box_protocol` | ~134,000 (including constants and callbacks) | No differences after correcting a previously missed return-field error |
| `box_rfid` | 6,000 sequences | No differences in those cases |
| `box485_buffer` | 300 sequences | No differences in those cases |
| `box485_rack` | 300 sequences | No differences in those cases |

A previous compilation/metadata comparison failed to detect a wrong return-field name in the protocol reconstruction. That error was found and corrected by the later differential tests. Mutation tests also showed that some changed implementations were not detected, demonstrating the limits of the test set. **No module achieved binary identity or a proven complete equivalent implementation.** Eight Box reconstructions remain incomplete. The system architecture maps and selected object references are explanatory summaries; the original function inventory and code are not publicly distributed.

Historical configuration/log analysis and recovered MCU message dictionaries add device-specific context but do not validate synthetic physical models. No physical fault was deliberately induced. The originals, runtime, complete private data and reconstruction files are not included in the public repository. See the [research update](research-update-2026-12-25.md).

## Separate MCU research archive — 25 December 2026

A further private archive reports emulation of five original MCU applications from reset in synthetic peripheral models. This is distinct from the host Cython sandbox described above. The reported 110 passing tests are not a physical printer test or independently reproduced result. See [MCU validation](../mcu/validation.md) for evidence classes, limitations and the distinction between package presence and active devices.

## Next verification steps

- Record original module hashes and ELF build information privately, and independently repeat the reported upstream matching on verified original files.
- Establish exact callable and control-flow evidence for individual claims, including error paths and the hardware/adapter variant that can reach them.
- Use source review and synthetic fixtures where appropriate, without importing vendor binaries or enabling hardware access in repository workflows.
- Compare with community implementations as independent references, not interchangeable firmware.
- Keep unconfirmed defect candidates private until reviewed; follow [safe reporting](../../SECURITY.md) for safety or security issues.

Only original analytical descriptions, sanitized observations and appropriately attributed references are published. See [licensing](../../LICENSING.md) and [maintenance guidance](../../AGENTS.md).
