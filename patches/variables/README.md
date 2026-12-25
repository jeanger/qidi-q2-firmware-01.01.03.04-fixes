# F12 — Atomic updates for saved variables

18 December 2026 · QIDI Q2 · QD_Q2_SOC_01.01.03.04_20261123_Release_NA

The stock save_variable, cmd_SAVE_VARIABLE and _save_ai_error_code methods open the live settings file in write mode before serialization completes. An exception can leave it empty or incomplete. We reproduced truncation offline. The observed device did not suffer a power failure or settings loss. Only the SAVE_VARIABLE command was exercised deliberately on hardware.

[F12.patch](F12.patch) applies to klippy/extras/save_variables.py. Credit to [muchak1994-lpg’s atomic save module](https://github.com/muchak1994-lpg/qidi-q2-0204-tweaked/blob/0fc11f53d1122459c6391c7bb9db195e01efad78/modules/save-variables-atomic/module.json) for the approach. This implementation locks the entire read, update, replace and cache refresh sequence within one instance. It reads the latest file, retains other sections and checks the serialized Variables entries before writing. External programs and other instances do not share the lock. Concurrent execution of writers has not been established on this printer. The later static review identifies native Box writers that bypass this patch.

Identical bytes skip replacement. Changed bytes go into a temporary file in the same directory. The code preserves owner, group and mode, syncs file data, calls os.replace and syncs the parent directory. If directory sync fails after replacement, the new value may already be visible. The module attempts to refresh its cache and retries the directory sync on the next update. Check the actual state before repeating an operation.

Use a regular single-link UTF-8 file. ConfigParser may change formatting and remove comments. Extended attributes and special ACLs are not copied. Replacement changes the inode, which matters for watchers and open handles. A hard interruption can leave a temporary file. The initial creation of a missing file still starts with an empty file. This change does not address SAVE_CONFIG_QD (F05).

## Follow-up — 25 December 2026

[Box persistence and concurrency research](../../docs/qidibox/persistence-and-concurrency.md) confirms direct in-place writes in two compiled Box modules. F12 only protects its own Python update path; the native writers do not share its transaction or lock. Isolated tests of the exact F12 reader accepted empty and syntactically valid partial files, and a modeled stale-snapshot writer lost a key saved by the actual F12 update method. Real concurrent execution and power-loss behavior are not established. This finding limits the scope of the existing fix; its previous offline and device results remain valid within their tested scope. No additional patch or live-file experiment is approved.

## Offline verification

Use an unprivileged Linux account with Python 3.9+, GNU patch, a reviewed checkout and your private copy of the stock module. Keep CRLF intact. The runner verifies the input, applies the patch to a temporary copy, verifies the result, reverses the patch and verifies the original again. It executes both verified versions with mocked printer dependencies and synthetic settings. No live configuration is required.

```sh
python3 -I -B patches/variables/test_offline.py /path/to/stock/save_variables.py
```

| File | SHA-256 |
|---|---|
| Original | `4b7f1c7a0548d33ab59083a678a68bcfe7464ffbcb3ecb5eb93592d430f88160` |
| Patched | `5e3230ddfa4ea90fa8d46de80f96891a5179e0ca2ff63baa2cb4e6ccb6896ed8` |
| Patch | `e2e35c0f1361a213304a529ddbf6d345b8f08e5e9de939b7f97ed72cdce627a4` |

All 12 tests passed. They cover stock truncation, all three update paths, injected failures including directory sync, unchanged content, 40 updates across six worker threads, metadata, link rejection, previous external edits, invalid literals and first startup. Simulated failures cannot establish crash durability on eMMC.

## Device test

One Q2 returned to ready after the Klipper service restart. The saved file still matched the backup, but its modification time had advanced. The cause remains unknown. During the subsequent unchanged-value check, content, inode and modification time stayed constant. The SSH transcript alone does not confirm delivery of the repeated console commands.

| Step | Inode | Observed result |
|---|---:|---|
| Initial beep = 0 | 530770 | 1,873 bytes |
| beep = 1 | 530600 | Only the beep line changed |
| beep = 0 | 530770 | cmp and SHA-256 matched the original backup |

Owner and mode stayed qidi:netdev and 0644. No leftover .q2-vars-* files were found. The original inode number was reused. The before/after observations are consistent with replacement but cannot prove atomicity in isolation. Power loss, sustained operation, eMMC wear, write latency under print load and live rollback remain untested.

## Preparation and recovery

After successful verification, prepare a separate review copy from the repository root. Compare its digest with the patched row above.

```sh
(
  set -eu
  dst=$(mktemp -d)
  cp /path/to/stock/save_variables.py "$dst/"
  patch --binary --batch --forward --fuzz=0 -p1 -d "$dst" < patches/variables/F12.patch
  sha256sum "$dst/save_variables.py"
)
```

Follow the [maintenance precautions](../README.md). Confirm the active installation, original digest, directory write permissions for the service user and independent recovery access. Prevent new jobs, verify cold idle state with all heaters off and no pending saves. Stop Klipper and verify it has exited. Back up the module and configured saved_variables.cfg locally and off-device with verified hashes. Keep settings private.

Replace only the Python module, preserving ownership and mode. Check syntax using the printer’s interpreter and verify the installed digest before starting Klipper. Check readiness, logs and retained settings. If startup or persistence fails, stop the idle, cold service, preserve the current files and restore the verified original module. Restore the settings backup only if required, as that discards subsequent changes. Verify hashes and permissions before restarting. Never test by cutting power to a running printer.

Changes dated 18 December 2026 to save_variables.py (Dushyant Ahuja, 2020 and Kevin O’Connor, 2016–2020) and the test runner are distributed under [GPLv3](../box/COPYING). Retain the original notices.
