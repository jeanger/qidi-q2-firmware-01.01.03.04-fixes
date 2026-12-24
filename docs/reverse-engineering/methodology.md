# Static analysis methodology and evidence levels

The project uses offline analysis on private copies of the installed firmware. No module is imported into a Python runtime, loaded on another printer or executed for the purpose of reverse engineering. No safety mechanism is disabled.

## Evidence classes

| Level | What it establishes | What it does not establish |
|---|---|---|
| Device inventory / process mapping | Presence, byte size and mapping at capture | Source identity, execution or correctness |
| ELF and DWARF inspection | Architecture, symbols and available source-location information | Full original source or valid behavior |
| Disassembly and constant analysis | Specific verified branches, calls and constants | Complete state machine or hardware behavior |
| Reconstructed Python | An explanatory model or candidate representation | Original source, equivalent execution or safe deployment |
| Recompilation comparison | Similarities for the exact compared build and compiler conditions | Semantic equivalence without further verification |
| Supervised hardware observation | Observed behavior on that device under those conditions | General compatibility or safety certification |

## Initial Box reconstruction, 24 December 2026

Earlier project analysis confirmed AArch64 ELF/Cython symbols and debug information in relevant Box modules; see [F22](../qidibox/f22-unload-state-machine.md) for a specific independently inspected branch.

A separate AI-assisted offline reconstruction subsequently produced readable Python representations for all twelve Box shared objects. The reconstruction report identifies Cython 3.2.8 and Python 3.9 as the original build environment. That identification and its compiler comparison have not been independently repeated here.

Four modules (box485_buffer, box485_rack, box_rfid, box_protocol) were reported to have been recompiled and compared for strings, source-position tables and signatures. The report explicitly notes compiler differences and does not claim instruction-for-instruction equivalence. The other eight modules are drafts with unresolved statements, guessed branches and placeholder implementations. All twelve private Python files passed a syntax-only AST parse during a separate local review. That is not an import, execution, semantic verification or hardware test.

Neither the original vendor binaries nor reconstructed Python are part of this repository. Do not use any reconstructed code as a replacement module. No recovery procedure follows from a syntax check or a partial reconstruction.

## Next verification steps

- Record original module hashes and ELF build information privately, and identify the correct upstream revision by actual source comparison.
- Establish exact callable and control-flow evidence for individual claims, including error paths and the hardware/adapter variant that can reach them.
- Use isolated review and synthetic fixtures where appropriate, without importing vendor binaries or enabling hardware access.
- Compare with community implementations as independent references, not interchangeable firmware.
- Keep unconfirmed defect candidates private until reviewed; follow [safe reporting](../../SECURITY.md) for safety or security issues.

Only original analytical descriptions, sanitized observations and appropriately attributed references are published. See [licensing](../../LICENSING.md) and [maintenance guidance](../../AGENTS.md).
