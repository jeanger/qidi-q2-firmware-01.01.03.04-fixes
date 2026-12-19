# References and attribution

- https://github.com/QIDITECH/QIDI_Q2/issues
- MAC: https://github.com/QIDITECH/QIDI_Q2/issues/28
- AI packaging: https://github.com/QIDITECH/QIDI_Q2/issues/36
- LIS2DW: https://github.com/QIDITECH/QIDI_Q2/issues/39
- Adaptive mesh: https://github.com/QIDITECH/QIDI_Q2/issues/42
- Config preservation: https://github.com/QIDITECH/QIDI_Q2/issues/43
- Klipper FIFO fix: https://github.com/Klipper3d/klipper/commit/6269dda56bb7c08263153b18715d08e2d964bcab
- Community patch: https://github.com/rayaanatif/qidi-q2-accelerometer-fix
- Flasher research: https://github.com/thelegendtubaguy/Qidi-Max-4-Optimized/tree/ffb302997910b0a02ac8a18b6e23274109d208f2
- Alternative architecture: https://github.com/cedbossneo/q2-offload
- Stock tuning: https://github.com/muchak1994-lpg/qidi-q2-0204-tweaked
- [Q2 Tweaked probe retry module](https://github.com/muchak1994-lpg/qidi-q2-0204-tweaked/blob/0fc11f53d1122459c6391c7bb9db195e01efad78/modules/probe-retry-fix/module.json) inspired F13; its credits refer to Valve-Oil (thelegendtubaguy) and the Max4/Plus5 work.
- [Q2 Tweaked Z-offset persistence module](https://github.com/muchak1994-lpg/qidi-q2-0204-tweaked/blob/0fc11f53d1122459c6391c7bb9db195e01efad78/modules/z-offset-persistence/module.json) is the basis for F15. The macro input hash differs from the audited Q2.
- [pavver’s Q2 configuration](https://github.com/pavver/qidi-q2-klipper-config/blob/62c4b6e57e06067d9a71be9ba27473f2a4adea8b/custom_overrides.cfg) inspired the late include approach, M204 handling, 6000 trial and electronics monitoring. The audit used individual local snippets and retained the vendor board fan settings.
- [Klipper M204 behaviour](https://www.klipper3d.org/G-Codes.html#g-code-commands), [driver status](https://www.klipper3d.org/Status_Reference.html) and [MCU configuration](https://www.klipper3d.org/MCU_Commands.html#low-level-micro-controller-configuration).

No claim that this project originated the FIFO fix or flasher. External projects retain their licenses. Verify current instructions and hardware compatibility.

The upstream commit and QIDI issues #28, #36, #39, #42 and #43 were rechecked during the 12 December review. Issue reports are community evidence, not statements or acceptance tests from QIDI. Package and device coverage varies between reports. In particular, issue #42 notes the likely dependence of front-edge purge lines on the original mesh extent, and issue #43 reports configuration loss on updates; neither should be generalized without checking the relevant firmware and G-code.

- [Community Fluidd Box fix](https://github.com/Jonathall/qidi-q2-fluidd-box-fix) motivated the F17 investigation. F17 uses an independent standalone add-on rather than distributing a modified vendor bundle.
- [QIDI Q2 issue #19](https://github.com/QIDITECH/QIDI_Q2/issues/19) and [community Box feed report](https://www.reddit.com/r/QIDI/comments/1xcugvt/qidi_q2_combo_extruder_jams_and_repeated_wrapping/) report similar symptoms, not a proven common root cause. See [F19](19-box-sync.md). [Issue #32](https://github.com/QIDITECH/QIDI_Q2/issues/32) documents a separate Box runout/toolchange problem.
