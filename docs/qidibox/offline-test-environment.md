# Reproduce the QIDI Q2 host-side offline test environment

25 December 2026 — research tooling, **not an installer or a hardware test**.
The aim is to run the actual ARM64 QIDI Klipper host modules on a separate x86-64
computer, compare their behavior with a proposed extension, and retain the same
private input files for regression tests. This is independent of the public
fixture suite (`tools/check_repo.sh`). No printer firmware is modified or flashed.

## What runs where

```mermaid
flowchart TD
    A[Local x86-64 Linux / WSL2] --> B[Bubblewrap isolated process]
    B --> C[QEMU ARM64 user-mode emulator]
    C --> D[Debian 11 and Python 3.9]
    D --> E[Local QIDI Klipper host copies]
    E --> F[Synthetic MCU replies and temporary files]
```

This is **host-side** execution, not a virtual Q2 with a simulated MCU executing
real firmware. QEMU executes AArch64 Linux userspace instructions; the Klipper
`-i`/`-o` file mode writes MCU protocol output to a file instead of sending it to
hardware. The separate [MCU research](../mcu/README.md) has different prerequisites
and evidence levels. Neither can establish physical filament movement or thermal
behavior on a real printer.

| Item | Observed working reference setup |
|---|---|
| Local host | Ubuntu 24.04.5 LTS, x86-64, WSL2 |
| Guest userspace | Debian 11 (Bullseye), ARM64 |
| QEMU | `qemu-user-static` 8.2.2 (`1:8.2.2+ds-0ubuntu1.20`) |
| Guest Python | 3.9.2 |
| Bootstrap tool | debootstrap 1.0.134ubuntu2 |
| Isolation | bubblewrap, separate namespaces, read-only root and inputs, UID/GID 65534, capabilities dropped, temporary writable filesystems |
| Q2 host baseline | Q2 package 01.01.03.04 (NA); modified printer with existing F12 installed |
| Active Box variant | One V1 USB Box; firmware 02.03.01.13 |

These are recorded reference versions, not a compatibility guarantee or a
requirement to downgrade a newer host. Other Linux setups and firmware versions
have not been tested. On the audit printer, only the mount namespace worked;
network/PID/IPC/UTS namespace creation failed with `Invalid argument`. Do not work
around this by weakening isolation or installing emulation tools on the printer.

### Evidence versus public helper status

The operator executed the original-module tests and full-host baseline on the
reference setup; their results are recorded below. The new public
[`host_boot.py`](../../tools/qidi-lab/host_boot.py) is a standalone reproduction
helper using the same file-mode approach, with an explicit isolation preflight
and ready marker. **The operator subsequently ran the published helper end-to-end successfully**, from the public revision `20c30e1b1f026bb4224e3dced4cd419bc3ec7ed1` on the same prepared WSL/ARM64 reference lab and private inputs. The isolation-only test and the full-host baseline both exited 0 with their expected markers. It had also passed syntax, sandbox refusal outside the sandbox, and synthetic config-masking checks. This verifies the public host runner, not an independent clean bootstrap on another machine. The separate public dictionary extractor still has synthetic tests only; the boot used dictionaries obtained in earlier private research.

## 1. Prepare a local Linux computer

All commands in this guide run in a local Linux/WSL shell unless labelled
otherwise. Do not run these commands in the printer's SSH shell. Use a disposable
VM with no network or access to sensitive host data if the origin of a program
is uncertain. Bubblewrap plus QEMU provides useful isolation, not a guarantee
against hostile code or a kernel/emulator vulnerability. Use only reviewed,
locally authorized inputs and reviewed test scripts. Do not expose a printer over
the Internet. Do not bind the host root, Windows drives, host devices, D-Bus,
Docker sockets, or real printer paths into the execution environment.

From a local checkout of this public repository, record `git rev-parse HEAD` and
review the two helper files before using them. Keep all private files **outside**
that checkout. Use current signed package repositories; do not disable signature
checks to make a bootstrap work. If the required release is unavailable, stop and
record the blocker rather than silently switching versions.

```bash
PUB=$(pwd -P)   # run from the public repository root
uname -m
sudo apt-get update
sudo apt-get install qemu-user-static debootstrap debian-archive-keyring bubblewrap
qemu-aarch64-static --version
debootstrap --version
```

Probe local namespace availability (no vendor code is executed):

```bash
sudo bwrap --unshare-all --die-with-parent --ro-bind / / /bin/true
```

The broad read-only root bind in this one `/bin/true` probe is **not** the runner
used for native module tests. If the probe fails, use another isolated local
Linux environment; do not omit namespace isolation.

## 2. Bootstrap the ARM64 userspace

Use a new Linux path, not `/mnt/c` or a home path inaccessible to the sandbox UID.
The `/var/tmp` parent is traversable; the private input directories below will
have restricted permissions.

```bash
LAB=$(sudo mktemp -d /var/tmp/qidi-lab.XXXXXX)
sudo chmod 755 "$LAB"
ROOT="$LAB/debian-arm64"
sudo debootstrap --arch=arm64 --foreign --variant=minbase \
  --include=python3,python3-requests,python3-pyudev \
  bullseye "$ROOT" https://deb.debian.org/debian
file "$ROOT/bin/dash"
cat /proc/sys/fs/binfmt_misc/qemu-aarch64
```

In the observed WSL setup, the binfmt handler was enabled with flags `POF` (`F`
means the interpreter is opened at registration). Complete the second stage only
after validating the ARM64 interpreter registration. A symlink `bin/sh -> dash`
alone does not establish ARM64 identity. If binfmt is missing, fix registration
on the local Linux host and test again; never use the printer as a substitute.

```bash
sudo install -m 0755 /usr/bin/qemu-aarch64-static "$ROOT/usr/bin/"
sudo chroot "$ROOT" /debootstrap/debootstrap --second-stage
sudo chroot "$ROOT" /bin/uname -m
sudo chroot "$ROOT" /usr/bin/python3 --version
sudo chroot "$ROOT" /usr/bin/python3 -c \
  'import platform, requests, pyudev; print(platform.machine()); print("Imports OK")'
```

Recorded result: `aarch64`, `Python 3.9.2`, `Imports OK`. Use `chroot` only for
installing trusted distribution packages and checking this base userspace, **not**
for loading QIDI modules. A chroot alone is not the isolation boundary.

Install the further dependencies used by the full reference boot:

```bash
sudo chroot "$ROOT" apt-get update
sudo chroot "$ROOT" apt-get install --no-install-recommends \
  python3-serial python3-cffi python3-greenlet python3-jinja2 \
  python3-numpy python3-scipy python3-crcmod
```

Do not install missing vendor services on the printer. PySerial is needed by the
native multi-color controller import. Missing optional UI/AI dependencies in the
full host are discussed below.

## 3. Set up and check the isolated runner (no private files needed)

In the same shell:

```bash
MODS="$LAB/mods"
TESTS="$LAB/tests"
sudo install -d -m 0755 "$TESTS" "$ROOT/mods" "$ROOT/tests" "$ROOT/out"
sudo install -d -m 0750 -o root -g 65534 "$MODS"
sudo install -m 0644 "$PUB/tools/qidi-lab/host_boot.py" "$TESTS/"
```

Use these dedicated directories only; do not create submounts inside them. `MODS`
is read-only inside the sandbox, accessible to the sandbox group (65534 on the
reference host), not world-readable. `TESTS` initially contains only public code.
Set the function once in the local Bash session:

```bash
qidi_lab() {
  case "$ROOT" in /var/tmp/qidi-lab.*/debian-arm64) ;; *) echo "Unexpected lab root" >&2; return 2;; esac
  test "$MODS" = "$LAB/mods" && test "$TESTS" = "$LAB/tests" && test "$ROOT" = "$LAB/debian-arm64" || return 2
  sudo timeout -k 5s 180s bwrap \
    --unshare-all --die-with-parent --new-session \
    --ro-bind "$ROOT" / \
    --ro-bind "$MODS" /mods \
    --ro-bind "$TESTS" /tests \
    --dev /dev --proc /proc \
    --perms 1777 --tmpfs /tmp \
    --perms 1777 --tmpfs /home \
    --perms 1777 --tmpfs /out \
    --chdir /tmp --uid 65534 --gid 65534 --cap-drop ALL \
    --clearenv --setenv HOME /tmp --setenv PATH /usr/bin:/bin \
    --setenv LC_ALL C.UTF-8 --setenv OPENBLAS_NUM_THREADS 1 \
    --setenv LAB_HOST_NETNS "$(readlink /proc/self/ns/net)" \
    --setenv LAB_HOST_PIDNS "$(readlink /proc/self/ns/pid)" \
    /usr/bin/qemu-aarch64-static /usr/bin/python3 -B -u "$@"
}
qidi_lab /tests/host_boot.py selftest
```

The operator observed `LAB_SELFTEST_OK` and exit 0 with an empty module directory, then again at the start of the full boot. This is a stronger check than the initial reference run's `aarch64`, `UID: 65534`, `Sandbox OK` probe.
It checks namespace separation, lack of capabilities, `NoNewPrivs`, relevant
mount flags, temporary filesystems, absence of common host-device/socket paths,
and no non-loopback interfaces. It is not a security certification. The runner
has a 180-second wall-clock limit, not a complete resource-control policy. A failed
check is a blocker; do not remove checks or run a native test in a plain chroot.

Typical WSL issue: `Can't find source path ... Permission denied` can happen
when the namespace UID cannot traverse the enclosing home directory. Use the
`/var/tmp` lab path; do not open permissions on the actual home directory. If
private inputs are unreadable, check only the dedicated local directory ownership
and group traversal. Do not relax the sandbox or expose all private files.

`/home` is a new RAM filesystem, not the host home; the synthetic filament DB
fixture and full-host runner require it to be writable. `/out` and `/tmp` are also
volatile. Never bind a real device directory or persistent printer configuration
as writable. Output to stdout/stderr can be captured in a protected local log.

## 4. Supply authorized local inputs for native tests

The environment and public helpers can be built without a QIDI printer. Native
module and full-host tests cannot be self-contained without the matching vendor
software. This repository does **not** distribute proprietary `.so` files,
firmware images, MCU dictionaries, complete vendor trees, private reconstructions,
real printer configs, logs or private test fixtures. Obtain the files from your
own authorized local backup/device/package; respect licensing and keep them
private. Record their hashes and firmware versions. The following is an optional
read-only capture, not a prerequisite for the environment self-test.

For the full-host baseline the layout is:

| Inside sandbox | Local input |
|---|---|
| `/mods/klippy/` | Exact installed host code, including original AArch64 shared objects and helper libraries |
| `/mods/cfg/` | Private copy of active printer config and resolved includes, including saved variables |
| `/mods/filament-0.4.json` | Local filament catalog needed by this V1 reference boot |
| `/mods/mcu.dict` | Matching mainboard Klipper dictionary |
| `/mods/THR.dict` | Matching toolhead dictionary |
| `/mods/box.dict` | Matching V1 USB Box dictionary |
| `/tests/` | Original public helper or locally reviewed synthetic test scripts; no real machine access |

If an authorized backup already contains these files, use it instead of SSH.
Create a private working directory (`PRIVATE`) outside Git and arrange the
extracted files under `STAGE` with the layout used below. The environment
self-test does not require either directory.

For a narrower native-module test, a private module tree and synthetic mocks can
be enough; a full real configuration and MCU dictionaries are unnecessary in that
case. Do not publish the private fixture or assume a test of the mock is a test of
native code.

### Optional read-only capture from the printer

Use the verified local SSH destination for your own printer, authenticate normally
and verify the SSH host key. Obtain explicit owner permission before access.
Capture while the printer is idle and the configuration is not changing; this is
not a consistent snapshot of a running print or a full system backup. The example
paths match the reference Q2; check them on your own printer first. Run the
following from the **local** shell; `PRINTER` must be set by the operator to their
own verified SSH destination (not a literal placeholder).

```bash
PRIVATE=$(mktemp -d "$HOME/qidi-lab-private.XXXXXX")
chmod 700 "$PRIVATE"
# Set PRINTER to your own verified local SSH destination before continuing.
(umask 077; ssh "$PRINTER" \
  'tar --exclude="*/__pycache__" --exclude="*.pyc" -czf - -C /home/qidi klipper/klippy printer_data/config QIDI_Client/resource/filament_config' \
  > "$PRIVATE/host-config-private.tar.gz") && gzip -t "$PRIVATE/host-config-private.tar.gz"
```

Check the SSH/tar exit status and archive integrity. No logs are requested, no
printer services are stopped, and no files or packages are changed on the
printer. The archive is private even if no logs are included. It may contain
identifiers, credentials, personal settings and proprietary code. Do not upload
it to GitHub or paste it into a public issue. Extract only a reviewed archive
from the authorized machine, as your unprivileged local user, in the private
staging directory (never as root):

```bash
mkdir -m 700 "$PRIVATE/stage"
tar -xzf "$PRIVATE/host-config-private.tar.gz" -C "$PRIVATE/stage"
STAGE="$PRIVATE/stage"
find "$STAGE/printer_data/config" -type l -print
```

The observed reference capture had three config symlinks with missing targets:
`.qidi_filaments`, `fluidd.cfg`, and `KAMP`. Confirm the actual link targets on your
own device before reading them. Only if they are the expected owner-authorized
filament/config files, copy those specific targets using `tar -h`, into a separate
private archive and staging directory. Do not dereference the entire printer
filesystem. For the reference names:

```bash
(umask 077; ssh "$PRINTER" \
  'tar -chzf - -C /home/qidi/printer_data/config .qidi_filaments fluidd.cfg KAMP' \
  > "$PRIVATE/linked-config-private.tar.gz") && gzip -t "$PRIVATE/linked-config-private.tar.gz"
mkdir -m 700 "$PRIVATE/links"
tar -xzf "$PRIVATE/linked-config-private.tar.gz" -C "$PRIVATE/links"
for name in .qidi_filaments fluidd.cfg KAMP; do
  if test -L "$STAGE/printer_data/config/$name" && test -e "$PRIVATE/links/$name"; then
    unlink "$STAGE/printer_data/config/$name" && cp -a "$PRIVATE/links/$name" "$STAGE/printer_data/config/"
  fi
done
```

This changes only the local staging copy; original printer symlinks stay intact.
Resolve any other required include separately. Preserve the archive for comparison.

### Local MCU dictionaries (no firmware flash)

The full file-output boot needs the message definitions for each matching MCU.
The three V1 reference applications contained a zlib-compressed Klipper identify
JSON dictionary. The local-only
[`extract_dictionary.py`](../../tools/qidi-lab/extract_dictionary.py) scans an
authorized **raw application image** for one structurally valid dictionary,
requires the expected internal version, bounds input/output size and refuses to
overwrite an existing output. It does not read, write or execute an MCU.
Obtain the matching raw images from your own authorized copy of the firmware
package or use already verified local dictionaries. Do not flash anything,
substitute an upstream dictionary or assume a staged package is installed.

| Local dictionary output | Image version | Expected internal dictionary version on reference setup |
|---|---|---|
| `mcu.dict` | 02.01.01.09 | `02.01.01.09` |
| `THR.dict` | 02.02.01.08 | `02.02.01.08` |
| `box.dict` | 02.03.01.13 (V1 USB) | `KLP_MCU_MKS_V2_1.1.3` |

The Box string is an internal build identifier, not evidence that the hardware
is the separate RS485 V2 Box. Compare the package baseline, installed MCU
identity, and dictionary provenance; see [MCU inventory](../mcu/firmware-inventory.md).
The extractor was tested with synthetic zlib/JSON fixtures (valid, wrong version,
truncation, duplicate dictionary, existing output) only. If the authorized image
format is different, stop. A log message count is not a full dictionary. The
following commands require `MCU_IMAGE`, `THR_IMAGE` and `BOX_IMAGE` to be set to
verified local raw image paths by the operator:

```bash
python3 "$PUB/tools/qidi-lab/extract_dictionary.py" "$MCU_IMAGE" "$PRIVATE/mcu.dict" --expected-version 02.01.01.09
python3 "$PUB/tools/qidi-lab/extract_dictionary.py" "$THR_IMAGE" "$PRIVATE/THR.dict" --expected-version 02.02.01.08
python3 "$PUB/tools/qidi-lab/extract_dictionary.py" "$BOX_IMAGE" "$PRIVATE/box.dict" --expected-version KLP_MCU_MKS_V2_1.1.3
```

Save the input and output hashes locally. Do not distribute the dictionaries,
images or raw protocol dumps. If exact dictionaries cannot be obtained, the
full-host test is blocked; use the environment self-test or narrower module
fixtures instead.

### Copy the private inputs into the disposable lab

Ensure `MODS` is the new empty directory from step 3. This copies only local
staging data, not the original printer files:

```bash
sudo cp -a "$STAGE/klipper/klippy" "$MODS/klippy"
sudo cp -a "$STAGE/printer_data/config" "$MODS/cfg"
sudo cp "$STAGE/QIDI_Client/resource/filament_config/filament-0.4.json" "$MODS/filament-0.4.json"
sudo cp "$PRIVATE/mcu.dict" "$PRIVATE/THR.dict" "$PRIVATE/box.dict" "$MODS/"
sudo chown -Rh root:65534 "$MODS"
sudo chmod -R u+rwX,g+rX,o-rwx "$MODS"
sudo sha256sum "$MODS/klippy/extras/box_extras.so" "$MODS/klippy/extras/save_variables.py"
```

Reference digests for the particular native F12 tests (not a generic firmware
compatibility list):

| File | SHA-256 |
|---|---|
| Original `box_extras.so` | `9246a7cd4508660bd1f137afa46835102bbb8116af4eb9f72735ffa1530883ab` |
| `save_variables.py` **with existing F12** | `5e3230ddfa4ea90fa8d46de80f96891a5179e0ca2ff63baa2cb4e6ccb6896ed8` |

A different hash is not permission to deploy or adapt a patch. An untouched
stock `save_variables.py` is expected to differ. Other files and existing
modifications affect full-host behavior; record their exact identities privately.

## 5. Full-host baseline boot in file mode

First rerun the isolation self-test. Use a private, local output log; only share
sanitized markers, relevant errors and hashes. The helper copies config into
`/home` in RAM, masks `d_bus_service_manager` and `ai_func_manager` in that copy,
provides explicitly synthetic zero/default replies to MCU queries and runs `M115`
with Klipper file input and file output. It does **not** model actual electrical
or physical sensor behavior. Optional missing legacy UI imports may be represented
by inert placeholders, which the helper reports. Do not treat this as a test of
those services or of all the original boot paths.

```bash
qidi_lab /tests/host_boot.py selftest
LOG=$(mktemp "$PRIVATE/boot.XXXXXX.log")
qidi_lab /tests/host_boot.py boot > "$LOG" 2>&1
RC=$?
printf 'Exit code: %s\n' "$RC"
grep -E 'LAB_(SELFTEST_OK|READY|BASELINE_OK|DISABLED_SERVICES|OPTIONAL_STUBS|SYNTHETIC_QUERY)|LAB REFUSED' "$LOG"
```

For the public helper, require **both** exit code 0 and `LAB_READY` plus
`LAB_BASELINE_OK`. The previous private runner sometimes returned shell exit 0
while Klipper itself printed `exit -1`; this was a failure, not a passed start.
The operator observed all three markers and exit 0 in the published helper. Expected logged boot-reason errors for the three synthetic MCUs were also present; these are not physical MCU errors. Both UI/AI sections were omitted, the optional legacy D-Bus/GI stubs were reported, and I2C/load-cell query replies were synthesized. Do not suppress errors to make a run pass.

Reference boot troubleshooting:

| Symptom | Reference explanation / next check |
|---|---|
| `ModuleNotFoundError: serial` | Install `python3-serial` in the guest rootfs only. |
| `Read-only file system: /home/qidi` | The synthetic fixture needs the isolated `/home` tmpfs; never bind the actual home or printer directory. |
| `shutil.Error` for config symlinks | Verify and materialize the required local config link targets as above. |
| Missing `git` message from version query | The reference boot continued; no Git metadata in the copied host tree. |
| `ModuleNotFoundError: dbus_fast` | Original D-Bus service cannot load in the minimal guest. The known offline-only omission is the two UI/AI sections above. Do not disable other sections or actual hardware protections to get a successful boot. |
| MCU query warnings, synthetic sensor configuration failure, serial path absent | Expected limitations of file mode, not physical measurements. Assess readiness and actual errors separately. |
| Unknown MCU protocol command / dictionary mismatch | Stop and obtain the exact compatible local dictionaries. No guessing or flashing. |

The recorded full-host baseline reached `MultiColorController is ready.` and
exited normally in the older private runner, with the two QIDI service sections
omitted and MCU replies synthesized. No experimental F12-Box extension was
loaded in that baseline. This is not a complete unmodified vendor boot, or a
successful print. The public helper subsequently reproduced the ready baseline on the same operator-prepared WSL/ARM64 lab. No new firmware, printer or MCU hardware was touched. An independently rebuilt lab on another host and the local dictionary extractor against actual matching application files remain unverified.

## 6. Recorded native F12-Box checkpoints (25 December 2026)

The existing [F12 Python change](../../patches/variables/README.md) does not cover
all direct native writers. A private offline-only candidate redirects one
`BoxExtras.save_variable` method to the F12 atomic update path. It is **not**
released or approved for installation. The public environment is reusable for
other research and does not contain this candidate or its private fixtures.

| Check | Observation on reference setup | Limit |
|---|---|---|
| Direct native writer (original vs candidate) | Six synthetic values round-tripped, including false, None, empty string, nested data and Unicode. | Minimal original class instance; no hardware initialization. |
| Independent config section | Original removed it; candidate retained it. | Synthetic section, not a live device file. |
| Injected reload failure | Both raised the command error; new synthetic value was already on disk in both cases. | An error can follow a visible commit. Do not blindly retry. |
| Simulated native `EXTRUDER_LOAD` | 13 matching recorded writer calls during the load command in original and candidate; candidate status recorded 16 total writes including setup, 0 errors. Persisted variables matched, no cache/disk differences or shutdown in both fixtures. | Original modules with a synthetic reactor, sensors and motion model; not a real load or print. |
| Runtime rollback | Original class method restored following the isolated native tests. | Full-host rollback independently checked in the subsequent operator-run lifecycle probe below. |
| Full host (baseline only) | Ready phase reached with original Box modules and the earlier F12 Python file. | UI/AI sections omitted, synthetic MCU replies; candidate not loaded in this run. |
| Full host with candidate (subsequent lifecycle probe) | Three ready stages in the same interpreter: startup with candidate, internal restart with candidate, then internal restart after removing the candidate section in the RAM configuration. Both a native Box write and a real `SAVE_VARIABLE` command were checked; the synthetic values persisted, separate test section was retained during both candidate stages, wrapper did not stack, and original class method was restored after removal. Exit 0 and explicit completion marker. | Operator-reported output from the private lifecycle probe using the same offline assumptions; not a device reboot, print, full motion or hardware validation. |

The subsequent lifecycle output contained `F12_FULL_RESTART_PERSISTENCE_OK`, `F12_FULL_REMOVAL_OK` and `F12_FULL_LIFECYCLE_COMPLETE (offline only)`. The candidate reported one redirected write and zero errors per candidate stage. Its reported maximum durations were 44.7 ms at startup and 58.75 ms after restart, on the emulated RAM-backed test system. The private probe also checked the exact original method identity before loading the candidate on each restart. No live printer configuration or original `.so` was changed.

Reported maximum write durations were approximately 9.55 ms (direct probe) and
10.43 ms (flow probe) in QEMU on a RAM-backed test filesystem. These figures and the subsequent lifecycle timing are **not**
representative of printer eMMC latency or worst-case real-time behavior. No power
loss, overlapping real writers, alternative-adapter behavior, hardware restart,
long print or thermal/physical safety validation follows from these results.
See [persistence and concurrency](persistence-and-concurrency.md) for additional
writers that remain outside the candidate's scope. F19 and F22 remain separate
open physical investigations; do not reset slot state based on these results.

## 7. Record a result and keep the lab reusable

Report the public Git revision; host/guest/architecture/Python/QEMU versions;
input firmware labels and relevant hashes; isolation self-test result; specific
fixture or full-boot mode; explicit markers and exit status; omissions, synthetic
inputs, failures and limitations. Keep raw logs, firmware, dictionaries and
configs local. Redact credentials, IPs, MACs, serials, UUIDs, hostnames and device
or user identifiers before sharing excerpts. Never publish a private backup by
committing the lab or its extracted files. Use the repository issue template for
sanitized results, including unsuccessful runs.

Keep the original capture and test copies separate. Writable sandbox data is
lost on exit; preserve only intentional, sanitized evidence if needed. The guest
rootfs and private copied inputs persist outside the sandbox. To reuse the lab,
retain the printed `LAB`, `ROOT`, `MODS`, `TESTS` paths and the command definition
privately. If a later run is blocked, do not modify the real printer or loosen
isolation to unblock it. Follow [AGENTS.md](../../AGENTS.md) for any separate
physical maintenance decision.
