# Installation and rollback — research use only

**Do not install this module on a production or normally working printer merely
because the source is available.** The experimental candidate previously failed
during a print-start trial. The later partial observations are not a full
regression test. Use the offline laboratory first. No automated installer or
general deployment approval is supplied.

## 1. Compatibility and preparation

- Confirm the exact model, running firmware, V1 USB Box variant and original
  host module identity against the project baseline. A firmware version or a
  similar-looking hub alone is insufficient.
- Review [repository maintenance and safety gates](../../AGENTS.md). Use a cold,
  idle machine under exclusive local control; no queued print, movement,
  heating, active or paused job. Check heater targets and readiness, and keep
  physical safety functions unchanged.
- Have a verified local SSH recovery path and a private, off-device backup of
  the original module, configuration and saved variables. Record ownership,
  permissions and hashes. Do not copy private files into the public checkout.
- Review the published source and use the exact supplied files, or a separately
  reviewed locally built artifact. Check their hashes on the **local** computer
  from this directory:

```sh
sha256sum -c SHA256SUMS
file so/box_rfid_core.abi3.so
```

The supplied native library is ELF64 AArch64, not x86-64. The reference printer
uses Python 3.9 and glibc. A matching architecture and checksum do not establish
loading or behavioral compatibility. Do not install Rust/Cargo or alter system
packages on the printer.

### Optional local source build

On a separate suitable Linux build host, inspect `Cargo.toml` and `Cargo.lock`.
Use a current stable Rust toolchain compatible with the locked dependencies,
AArch64 Linux/glibc and Python's stable ABI. The documented crate build entry
point is:

```sh
cargo build --locked --release --features python
```

The resulting library (normally `target/release/libbox_rfid_core.so` on a native
AArch64 build host) needs the Python module filename `box_rfid_core.abi3.so`.
For a cross-build, explicitly configure the corresponding target, linker and
PyO3 environment. Inspect its architecture, dependencies and Python entry point.
The command is provided as a source-build entry point, not a newly verified
reproducible recipe or a guarantee of ABI compatibility. Record the toolchain
and hash of any independently built library; do not identify it as the supplied
artifact merely because the crate version is the same.

## 2. File-level integration

The observed reference printer used these paths:

| Role | Path |
|---|---|
| Original vendor module | `/home/qidi/klipper/klippy/extras/box_rfid.so` |
| Replacement Python adapter | `/home/qidi/klipper/klippy/extras/box_rfid.py` |
| Replacement Rust library | `/home/qidi/klipper/klippy/extras/box_rfid_core.abi3.so` |

Both replacement files are regular files with ownership `qidi:netdev` and mode
`0644` on the reference device. The original `box_rfid.so` must not remain in the
active directory alongside the Python adapter, or Python may import it instead.
No MCU flash, config section, new service, symlink or additional printer package
is required by this particular integration. Never replace other modules.

The following describes the historical file-level installation, not an
unattended installation script. Verify the actual service paths first, stage
the two reviewed files in a private root-owned directory, and check the
transferred contents against `SHA256SUMS`. For the supplied release files, the
expected identities are:

```text
ec043ace6c19659dc0cbce5102d2ccb51308f78e5f8ea2232333eaffe7ba3008  box_rfid.py
c3ee315c2fbf6f9b59385a01e2d0424f8f314a639d5e7a3b02bfeaed6c79e7b9  box_rfid_core.abi3.so
```

A different artifact is a separate research variant. Do not proceed if the
baseline or artifact is uncertain.

1. On the printer, verify readiness and cold/idle state using the reviewed
   [check_idle.py](../../tools/check_idle.py), then establish exclusive
   maintenance control. The preflight is a snapshot, not an interlock.
2. As root, record the original module metadata and SHA-256, with no change to
   the device. Verify that neither replacement filename already exists and
   that no prior replacement is active. The original file must be a regular
   non-symlink file. The previously documented stock backup hash was
   `6a196c69b79a70fe97eabfaeec84be9fbbd061a6bb7618fe773853f9a890fe78`;
   a mismatch blocks this historical procedure.
3. Create a new private root-owned backup directory outside the active Klipper
   tree. Copy the original with `cp -a`, compare it byte-for-byte, and copy the
   verified backup off-device. Never overwrite an existing backup.
4. Only after explicit approval and all checks, stop the actual Klipper
   service (`systemctl stop klipper` on the reference setup). Confirm that it is
   stopped before editing files. With the verified original safely backed up,
   move the active original out of the import directory into the backup
   directory under a distinct filename. Install the two stage files into the
   paths above using `install -o qidi -g netdev -m 0644` for each one.
   Verify the installed digests, ownership and absence of the original in the
   active directory. If anything differs or a file operation fails, restore
   the original before any restart; do not continue a partial installation.
5. On explicit approval start Klipper again. Check logs, readiness, plausible
   temperature and sensor values, and the actual loaded module. For the
   reference system, a read-only check after the start is:

   ```sh
   PID=$(systemctl show -p MainPID --value klipper)
   grep box_rfid /proc/"$PID"/maps
   ```

   The mapping should show the replacement shared object rather than the
   original vendor module. A successful import or a ready state is not a
   successful print or a passed RFID test.

If the host is not ready, reports an error, a Box loses communication or any
sensor/operation behaves unexpectedly, stop and use the verified rollback;
do not retry a failing flow or clear saved slot state by hand. Full device
validation would require separate supervised decisions and controlled normal
operation, not merely a restart. Never deliberately jam a feed or bypass a
sensor. If the printer cannot be made safely cold and inactive, seek vendor
service rather than attempting an uncertain recovery.

### 2026-12-27 adapter-only update observation

On the reference Q2 with an already installed replacement, only
`box_rfid.py` was changed. The installed native library and the supplied
native library matched SHA-256 exactly; it was not copied or reinstalled.
The previous adapter was backed up and compared byte-for-byte before the
service stop/start. The installed adapter hash and native library hash were
then verified, Klipper reached ready, and the native library was mapped in
the new process. This does not establish real RFID error-path behavior.

For an existing replacement, the old adapter is a separate rollback target
from the original stock module. Keep both backups under private control. A
separately installed RE051 alias was disabled by its adapter hash allowlist
after this update. Do not alter or bypass that guard to make the installation
appear fully compatible.

## 3. Rollback

Return to exclusive cold/idle maintenance, verify the off-device/original
backup hash and stop the actual Klipper service with approval. Remove only the
two verified replacement files from the active directory (retain them in a
separate private backup for diagnosis). Restore the exact previous original
`box_rfid.so` with its recorded ownership, mode and bytes, and verify that
the active directory contains no replacement module. Start Klipper only
after review. Check readiness and the process mapping, and retain the rollback
record. A successful file-level rollback was previously recorded; full device
function after rollback is a separate verification. No other module, settings
or MCU firmware should be changed by this procedure.
