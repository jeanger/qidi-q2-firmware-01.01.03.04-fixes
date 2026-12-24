# Q2 Klipper fork — upstream comparison

The second offline research pass identified [Klipper commit d7d9092a](https://github.com/Klipper3d/klipper/commit/d7d9092a920b3bd2bede4b570c66ddaa52df3f19), dated 3 August 2024, as the best matching upstream baseline. The commit exists; the full blob-history comparison has not been independently repeated here. This is strong evidence for the source baseline, not proof of the vendor's exact Git ancestry or the absence of later backports.

Reported file counts:

| Class | Files |
|---|---:|
| Byte-identical to baseline | 1,681 |
| Line-ending changes only | 154 |
| Modified | 40 |
| Added | 44 |
| Upstream files absent from captured tree | 267 |

There are 1,919 captured files (1,681 + 154 + 40 + 44); the 267 absent upstream files are not included in that count. The capture omits MCU source (`src/`) and some project metadata. Absence from the archive is not proof of deliberate removal by the vendor. The tree is **not pristine**: local changes F05, F10/F11, F12, F13 and F15 must be separated from vendor differences. The counts are not a count of bugs or of proprietary files.

Areas for comparison: motion/lookahead and print-feature filtering; MCU communications and homing; G-code error handling; thermal management; virtual SD/3MF and power-loss recovery; TMC and sensor changes; status interfaces. See the [26-item research register](../reverse-engineering/findings.md).

The host tree contains native modules that rely on vendor-specific MCU commands (load-cell sensing, interrupt-driven buttons and motor communication, among others). Their interfaces and MCU-side behavior need independent analysis. Do not assume compatibility with an upstream host/MCU combination; no complete MCU build or migration has been demonstrated. Source availability outside this capture remains open.

Next: repeat the comparison on a verified pristine install or vendor package, identify locally patched files, compare the selected upstream fixes and run isolated regression tests. No vendor diffs or source trees are distributed here.
