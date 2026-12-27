# F16 — ZRAM and memory management

**Classification:** Optional system optimization  
**Status:** Deferred / investigation blocked by apparent kernel limitations  
**Implementation:** None; no patch, installer, or kernel replacement  
**Blocker:** ZRAM and swap kernel support not established; available evidence suggests support is absent.

## Background and proposed configuration

The QIDI Q2 has approximately 487 MiB RAM. After disabling the failing AI application (F02), an earlier idle observation showed approximately 330 MiB available. A subsequent read-only snapshot showed **296 MiB available (61% of total RAM)**. These are point-in-time observations, not a measure of peak RAM demand during printing.

The untested candidate configuration was:

- 320 MiB logical ZRAM swap.
- A proposed 150 MiB ZRAM physical-memory budget (subject to kernel/interface support and measurement).
- LZ4 compression.
- No conventional eMMC-backed swap, to avoid swap write amplification on flash storage.

These settings were never applied. ZRAM consumes CPU cycles and RAM for compressed pages and metadata. No benefit or scheduling impact has been measured on the Q2's real-time control host.

## Read-only findings on the tested device

Observed with kernel `5.10.160`:

| Check | Observation | Interpretation |
|---|---|---|
| `uname -r` | `5.10.160` | Running QIDI kernel version |
| `free -m` | 487 MiB total, 177 MiB used, 20 MiB free, 288 MiB buff/cache, **296 MiB available** | Adequate idle headroom in this snapshot; not a peak-load test |
| `free -m` swap row | 0 MiB total, used, and free | No active swap |
| `cat /proc/swaps` | `No such file or directory` | Strong evidence that kernel swap support is disabled; `CONFIG_SWAP` not directly confirmed |
| `/sys/block/zram*` and `/sys/module/zram` | No matching entries reported | No visible active ZRAM block device or loaded module |
| `modinfo zram` | No module information returned | No discoverable ZRAM module via this command |
| `/proc/config.gz` | Not available | Runtime kernel configuration not accessible there |
| `/lib/modules/5.10.160/` | Not present | No installed module tree for the running kernel |
| Search for `zram` / `zsmalloc` modules | No files found | No available modules found in searched paths |
| `/boot/config-*` | No matching kernel config obtained | `CONFIG_SWAP`, `CONFIG_ZRAM` and related build options remain unverified |

The last three findings were reported following additional read-only checks; original full terminal output for those checks is not retained here.

**Important distinction:** Absence of `/proc/swaps` is stronger evidence of missing swap support than absence of a loaded ZRAM module. In upstream Linux 5.10, [mm/Makefile](https://github.com/torvalds/linux/blob/v5.10/mm/Makefile) builds swapfile.o with CONFIG_SWAP and [mm/swapfile.c](https://github.com/torvalds/linux/blob/v5.10/mm/swapfile.c) creates /proc/swaps. ZRAM can exist as a block device independently of swap support. The vendor kernel source was not verified. However, the actual kernel build configuration has not been recovered, so `CONFIG_SWAP=n` must not be presented as a verified fact. The absence of `/lib/modules/5.10.160/` does not exclude built-in kernel functionality. No kernel module load or swap activation was attempted.

## Reproduction / inspection commands

All commands below are read-only:

```sh
uname -r
free -m
cat /proc/swaps
ls -ld /sys/block/zram* /sys/module/zram 2>/dev/null
modinfo zram 2>/dev/null
if [ -r /proc/config.gz ]; then
    zcat /proc/config.gz | grep -E '^CONFIG_(SWAP|ZRAM|ZSMALLOC|CRYPTO_LZ4|IKCONFIG)='
fi
ls -la /boot
ls -la /lib/modules/$(uname -r)/
find /lib/modules \( -iname '*zram*' -o -iname '*zsmalloc*' \) 2>/dev/null
grep -E 'CONFIG_(SWAP|ZRAM|ZSMALLOC|IKCONFIG)' /boot/config-* 2>/dev/null
```

## Optional read-only measurements

The standalone [q2-observe Rust helper](../experimental/q2-observe/README.md) provides bounded memory observations and process summaries when diagnostic thresholds are crossed. It does not configure swap or change the kernel. Offline tests and cross-compilation establish no printer timing or memory-pressure result; F16 remains deferred.

## Decision

**F16 is intentionally not implemented.** The current idle memory headroom does not justify replacing the vendor kernel or modifying memory management without evidence of memory pressure during actual prints. A custom kernel introduces boot, hardware compatibility, supportability and real-time scheduling risks disproportionate to the unmeasured benefit.

Revisit only if sustained memory-pressure evidence demonstrates an actual need, and if a compatible, recoverable kernel build with the required features becomes available. Do not stress-test or modify the printer while printing.

Comparison with **Valve Oil** memory management and possible ZRAM kernel support remains a separate, unverified investigation; no claim is made about that firmware's capabilities.
