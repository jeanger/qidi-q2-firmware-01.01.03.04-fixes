# F16 — ZRAM and memory management

**Deferred investigation; optional optimization, not a confirmed firmware defect. No patch or installer.**

The audited Q2 has approximately 487 MiB RAM and no active swap in the recorded baseline. After disabling the failing AI application (F02), approximately 330 MiB was available in an observed idle snapshot. This does not establish peak memory demand during printing.

A candidate configuration discussed for future evaluation is 320 MiB logical ZRAM swap, a 150 MiB memory limit and LZ4 compression. These are proposed values, not tested settings. ZRAM would avoid conventional eMMC-backed swap writes but consumes RAM and CPU time; its benefit on this resource-constrained real-time control host is unproven.

Kernel support is a suspected blocker, not yet conclusively verified. Read-only checks on an idle printer may include:

```sh
uname -r
free -m
cat /proc/swaps
ls -ld /sys/block/zram* /sys/module/zram 2>/dev/null
modinfo zram 2>/dev/null
if [ -r /proc/config.gz ]; then
    zcat /proc/config.gz | grep -E '^CONFIG_(ZRAM|ZSMALLOC|CRYPTO_LZ4)=' 
fi
```

Missing module metadata or sysfs entries alone do not prove that the kernel lacks support. No kernel replacement, module loading, swap activation or memory configuration change is recommended at this stage. Establish actual memory pressure and CPU/scheduling impact before considering implementation. Do not stress-test or modify the host during a print.

Comparison with Valve Oil memory management remains open.
