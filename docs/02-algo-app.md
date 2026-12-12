# F02 — AI vision application fails during initialization

Confirmed runtime failure, strongly indicative of incomplete packaging. The original archive has not yet been independently unpacked in this investigation. The author of QIDI issue #36 reports examining the official package and finding missing compiled extensions; that is independent corroboration, not a locally repeated package audit.

algo_app.service launches /usr/local/bin/algo_app/main as root. The ARM64 PyInstaller executable uses Python 3.9 and NumPy 2.0.2. The application directory occupied 124 MiB, including about 49 MiB of model files.

```text
ModuleNotFoundError: No module named 'numpy._core._multiarray_umath'
OpenCV bindings requires "numpy" package.
```

No native .so files were found in the NumPy or cv2 package directories; other shared libraries were present. The service uses Restart=always, RestartSec=15, MemoryHigh=200M, MemoryMax=250M, Nice=19 and CPUAffinity=3. Failure intervals were about 18 seconds (~4800 attempts/day if continuous); 42 restarts were observed in one session. Each start recursively changes ownership and mode of the application directory. NAND write amplification was not measured.

Chinese configuration comments describe spaghetti, foreign-object, PEI and model movement detection. Inference and automatic actions were disabled in the inspected XML; regular and per-layer best-view capture were enabled. An independent API is configured on port 9010; authentication and exposure remain unverified.

Read-only checks:
```sh
systemctl show algo_app.service -p ActiveState -p SubState -p NRestarts -p ExecMainStatus
journalctl -b -u algo_app.service -n 40 --no-pager
find /usr/local/bin/algo_app/_internal/numpy -name '*.so*'
find /usr/local/bin/algo_app/_internal/cv2 -name '*.so*'
```

Local mitigation: stopped and disabled service while idle; inactive/dead/disabled verified. The optional helper requires the observed exit status and NumPy error before disabling the service. It has not yet been exercised on the physical printer. This does not repair AI detection and may affect timelapse or related functions. Verify camera/UI/recording separately. Restore the prior service state if needed; expect the failure to recur. Do not rely on AI detection for safe operation. Installing NumPy into the system interpreter is not an established repair for a frozen application.

Related report: https://github.com/QIDITECH/QIDI_Q2/issues/36
