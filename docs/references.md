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

No claim that this project originated the FIFO fix or flasher. External projects retain their licenses. Verify current instructions and hardware compatibility.

The upstream commit and QIDI issues #28, #36, #39, #42 and #43 were rechecked during the 12 December review. Issue reports are community evidence, not statements or acceptance tests from QIDI. Package and device coverage varies between reports. In particular, issue #42 notes the likely dependence of front-edge purge lines on the original mesh extent, and issue #43 reports configuration loss on updates; neither should be generalized without checking the relevant firmware and G-code.
