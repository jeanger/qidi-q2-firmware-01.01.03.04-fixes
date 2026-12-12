# F01 — Toolhead MCU firmware correction (LIS2DW)

This is the principal measured firmware correction in the audit. It is not a host-side configuration change. The original toolhead firmware delivered approximately 389 Hz instead of the configured 1600 Hz; the patched firmware delivered 1598.35 Hz. See [F01](../../docs/01-accelerometer.md).

## Scope and warnings

One QIDI Q2, SoC package 01.01.03.04 (NA), THR 02.02.01.08, UART /dev/ttyS4 at 500000 baud. The original toolhead application was 35056 bytes. The flasher reported an STM32F103-compatible target, 128 KiB flash and 72 MHz clock; this does not establish the silicon manufacturer. Do not extrapolate to other firmware images, boards or revisions.

The toolhead controls the extruder and heater as well as the accelerometer. An incorrect flash or interrupted transfer can render the printer unusable or unsafe. Do not flash a warm, active or unattended printer. Ensure stable power, a working independent recovery route and verified off-device backups. A snapshot of the application and bootloader is not necessarily a complete flash backup. No bootloader replacement, chip erase, firmware binary distribution or automatic updater is provided here.

## Attribution and exact tools used

- [Upstream Klipper correction](https://github.com/Klipper3d/klipper/commit/6269dda56bb7c08263153b18715d08e2d964bcab) — Kevin O'Connor.
- [QIDI issue #39](https://github.com/QIDITECH/QIDI_Q2/issues/39).
- [Q2-specific binary patch](https://github.com/rayaanatif/qidi-q2-accelerometer-fix), including [guide](https://github.com/rayaanatif/qidi-q2-accelerometer-fix/blob/main/docs/GUIDE.md).
- [Flasher at the commit used](https://github.com/thelegendtubaguy/Qidi-Max-4-Optimized/tree/ffb302997910b0a02ac8a18b6e23274109d208f2), by the Qidi-Max-4-Optimized contributors.

The audit used the following three files from that exact flasher commit. SHA-256 values were checked at the time:

| File | SHA-256 |
|---|---|
| scripts/flash_thr_firmware.py | `b68e3032bd22cb441f01648ec20dcfc8fe58cd822f9ae7cb81cca5679d9c6f0b` |
| scripts/thr_bootloaders.py | `1169da4cc843d6bf67fa0d11ed8a46d4b0d7f69095ea8d46f007141ab0923918` |
| firmware/max4-thr-lis2dw-fifo-v1.json | `8619820de91730a37be0e67dd66d38b2671c01b1b7508a032c5ec11f417cd5e1` |

The Q2-specific `tools/lis2dw_patch.py` was obtained from the community project's main branch at the time and placed locally in `scripts/lis2dw_patch.py`. Its source revision and file hash were not recorded. Do not assume a current main-branch copy is identical. Inspect the current upstream code and guide before considering a repeat. The original and generated application hashes below independently identify the tested binary pair; they do not establish trust in an arbitrary patch script. Upstream files could not be fetched again during this documentation update, so the historical procedure is recorded, not independently revalidated against current upstream source.

## Binary identities

| Item | Recorded SHA-256 |
|---|---|
| Original THR application | `1d34b4b0142f2a2047f08c2fae59d827bcee0adbd1563b4bd1de311dff8b2d62` |
| Patched THR application | `9d2360ba47ebd720dbef07a0a4ebaf26004360bca090997d7b4a118c41460ac9` |
| Original and post-flash bootloader (32 KiB) | `31f8344db7b091df5429960bc9cd06065e2188c3b8092e43fb65eb3f2833723c` |

The staged stock binary was `/home/qidi/update/QD_Q2_THR_02.02.01.08_20260303.bin`. It matched the application snapshot. A matching version string alone is not sufficient. **Stop if any required hash, hardware identity or bootloader compatibility check differs.** Do not generate or flash a different variant by trial and error.

## Recorded procedure (11 December 2026)

The commands below are a record of the successful local intervention, not a standalone installer. They assume an already reviewed and verified copy of the community tools, their dependencies and directory structure, an idle/cold printer, exclusive maintenance access and a documented recovery plan. Do not execute this document as a single script. Each stage requires inspection before the next.

1. With the printer running normally, confirm the firmware and measure the stationary accelerometer capture using `ACCELEROMETER_MEASURE CHIP=lis2dw` to start and stop sampling. Save the original CSV and configuration externally. The local observation was 1984 samples in approximately 5.097 s (recorded rate 389.08 Hz).
2. On the audited printer the community tools were staged under `/root/q2_thr_tools`. Verify their hashes against the table above. Stop the QIDI client and Klipper while the printer is cold and idle, and confirm no process holds the toolhead UART.

   ```sh
   systemctl stop qidi-client.service klipper.service
   lsof /dev/ttyS4
   ```

   A listed process is a blocker. An empty listing alone does not prove that no process can reopen the UART. Ensure no job or competing updater can start.

3. The first snapshot command used the printer's existing Klipper Python environment:

   ```sh
   cd /root/q2_thr_tools
   /home/qidi/klippy-env/bin/python scripts/flash_thr_firmware.py snapshot --output-dir dist/thr-before --printer-idle-confirmed
   ```

   Exit code 0; original application and application-region hashes recorded; bootloader reported supported. Compare the application against the stock file and the bootloader against the recorded hash. Copy the complete snapshot privately off-device and verify the copy **before any write**. The historical notes do not establish that the off-device transfer was completed.

4. Non-erasing bootloader probe, followed by another snapshot:

   ```sh
   /home/qidi/klippy-env/bin/python scripts/flash_thr_firmware.py probe --backup-dir dist/thr-before --reset --printer-idle-confirmed
   # Wait for the target to settle before the second snapshot.
   /home/qidi/klippy-env/bin/python scripts/flash_thr_firmware.py snapshot --output-dir dist/thr-after-probe --printer-idle-confirmed
   ```

   The probe reported reply 0102 and erase_requested=false; the second snapshot matched the original application and bootloader hashes. Stop on any discrepancy.

5. The community binary patcher scanned the original application and reported hardware-tested Template B at offset 0xbfa. It then produced a separate patched file.

   ```sh
   python3 scripts/lis2dw_patch.py scan dist/thr-before/application.bin
   python3 scripts/lis2dw_patch.py patch dist/thr-before/application.bin dist/THR-patched.bin
   sha256sum dist/thr-before/application.bin dist/THR-patched.bin
   ```

   Require the exact original/patched hashes above and the same supported scan result. Preserve the stock file. Do not modify the staged QIDI update package.

6. **Write stage — historical record only.** The following command was used after the preceding checks. The `--recover-to-stock` option requests the upstream recovery behavior; it is not a guarantee of successful recovery. Before repeating, review the exact pinned flasher source and recovery documentation, verify both backups externally, and ensure hardware recovery is available.

   ```sh
   /home/qidi/klippy-env/bin/python scripts/flash_thr_firmware.py transfer --image dist/THR-patched.bin --backup-dir dist/thr-before --reset --recover-to-stock --printer-idle-confirmed --confirm-write
   ```

   Recorded exit code 0, transfer_acknowledged=true, fell_back=false. At this stage verified=false; a transfer acknowledgment is **not** a successful read-back verification. Do not repeatedly flash or start the printer after an ambiguous failure. Follow the upstream recovery procedure.

7. After allowing the MCU to settle, read back and verify:

   ```sh
   /home/qidi/klippy-env/bin/python scripts/flash_thr_firmware.py snapshot --output-dir dist/thr-after-patch --printer-idle-confirmed
   /home/qidi/klippy-env/bin/python scripts/flash_thr_firmware.py verify --image dist/THR-patched.bin --backup-dir dist/thr-after-patch --original-backup-dir dist/thr-before
   ```

   Recorded exit code 0, verified=true; application matched the patched hash and the bootloader retained its original hash. Keep the verification report and snapshots privately.

8. Only after successful read-back, restart the original host services and check printer readiness. Verify all reported temperatures are plausible, targets are zero, toolhead communication is stable and all normal protections remain active. Stop if anything is abnormal. The local intervention restarted Klipper first, then qidi-client.

   ```sh
   systemctl start klipper.service
   systemctl start qidi-client.service
   ```

9. Repeat the stationary capture. The recorded result was 8349 samples in approximately 5.223 s (1598.35 Hz). Recalibrate input shaping on the specific printer using the normal vendor-supported procedure only after safe readiness and clearance checks. Do not copy the audit printer's shaper frequencies or increase motion limits based on this measurement. The test cube and subsequent cold-start Voron cube completed on the audited unit.

## Recovery and update implications

The original bootloader was preserved; there was no Katapult migration. The audit verified the changed application by read-back, not a complete restore-to-stock exercise. The backup and upstream recovery route are still essential. A QIDI firmware update may overwrite the application and reset calibration; recheck the application identity and sampling rate rather than blindly reapplying a binary patch. There is no claim of compatibility with future firmware or revisions.

No proprietary binaries or third-party flasher source are included. Original CSVs and post-patch calibration spectra are published in [accelerometer evidence](../../evidence/accelerometer/README.md). Full firmware verification reports are still missing.
