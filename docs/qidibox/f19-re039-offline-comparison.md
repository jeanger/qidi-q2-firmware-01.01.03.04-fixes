# F19 follow-up — how an idle slot affected buffer monitoring

27 December 2026

In an offline comparison, a change at an idle slot's filament inlet disabled buffer monitoring for the slot feeding the simulated print. This reproduced the behavior described in [RE-039](https://github.com/jeanger/qidi-q2-firmware-01.01.03.04-fixes/blob/main/docs/reverse-engineering/research-update-2026-12-25.md). An experimental host-side change preserved the expected response in all 48 cases involving another slot.

## What the comparison measured

The test ran the original ARM64 host modules with simulated printer inputs. Each of the four slots took a turn feeding the print. In each run, feed correction was either already active or initially idle. The test compared a steady input with two changes at each of the three other slots. The other inlet either continued to report empty or reported filament present again after 200 milliseconds.

After that event, the model reported a refilled buffer and then a sustained empty buffer. The table counts cases where the host issued both the wrapping alarm and a pause request during that final empty-buffer interval.

| Other slot's inlet | Original host | With experimental change |
|---|---:|---:|
| No change | 8 of 8 | 8 of 8 |
| Remained empty | 0 of 24 | 24 of 24 |
| Returned to present after 200 ms | 0 of 24 | 24 of 24 |

In the 24 cases where correction was active when the other inlet changed, the original host retained the correction after the simulated refill. With the experimental change, the feed setting returned to its baseline in all 24 cases. All six recorded measurements matched the original host in the eight steady-input controls.

## What this tells us about F19

The [historical F19 print](https://github.com/jeanger/qidi-q2-firmware-01.01.03.04-fixes/blob/main/docs/19-box-sync.md) continued moving after extrusion stopped. The operator reported leaving the other slots alone. Whether the host received a brief inlet transition during that print is unknown. A restriction in the filament path downstream of the buffer remains another possible explanation.

The 200 ms interval describes two events delivered to the simulated host. The test cannot establish which physical signals would reach it. The counts describe specific scenarios and give no estimate of failure frequency. The experiment measured host state and pause requests. Physical filament travel, actual stopping behavior, runout at the feeding slot and tool changes remain unverified in this comparison.

## Installation observation

After offline validation, the experimental host extensions were installed during a supervised cold-idle maintenance window. The host restarted and reported ready, with the buffer guard and the RE-051 extension active. This confirms startup integration only. No print or physical filament-feed test was performed.
