# Inside the QIDI Q2 Firmware

[Auf Deutsch lesen](Beschreibung.md)

**A sensor delivers barely a quarter of the expected readings. The AI vision service tries to start every 18 seconds. And the web interface won’t let you set the filament dryer to 45 °C. A look inside the Q2 reveals what’s going on, what you can fix and which factory settings you might want to keep.**

*19 December 2026 · About a 10-minute read*

For the most revealing test, the print head didn’t have to move a millimetre. I recorded just over five seconds of data from its accelerometer while the printer sat still. At the configured rate of 1,600 samples per second, I expected to find about 8,000 readings in the file. I counted 1,984.

You could print for months without spotting this. Even the automatic calibration routine can give you an answer. How much confidence should you place in that answer if you don’t know what went into it?

I investigated one Q2 with a QIDI Box, running the [NA release of firmware 01.01.03.04](docs/baseline.md). I made the changes one at a time on the same machine. The findings range from a firmware bug you can measure to a matter of personal preference about how much space to give log files. You can investigate each one separately.

## The missing samples

Several computers share the work inside the Q2. A small Linux board runs QIDI’s version of Klipper, the software that controls the printer. The mainboard and the toolhead each have their own microcontroller. In the browser, you interact with Fluidd, which gets its data from Klipper through a service called Moonraker. Where a fault occurs makes a big difference to the repair. Sometimes editing a text file is enough. In this case, the fix involved rewriting firmware on the toolhead.

The LIS2DW accelerometer on the toolhead helps Klipper measure vibrations. You may have seen their signature on a print. Just past a sharp corner, a series of faint ripples gradually fades away along an otherwise flat wall. This is known as *ringing*.

Klipper can reduce ringing by spreading a movement command over time so that the motion excites less vibration. To work out which filter to use for this technique, called *input shaping*, Klipper moves the print head through a range of frequencies and measures the response.

The trouble started when the toolhead tried to collect the readings. The sensor queues them in a small buffer. The firmware got the test for an empty buffer backwards. When the count showed that samples were still waiting, the routine treated the buffer as empty.

Kevin O’Connor [fixed the bug in Klipper](https://github.com/Klipper3d/klipper/commit/6269dda56bb7c08263153b18715d08e2d964bcab). I used [rayaanatif’s community patch for the Q2](https://github.com/rayaanatif/qidi-q2-accelerometer-fix) on my printer, which ran toolhead firmware 02.02.01.08. Then I repeated the test.

| Stationary toolhead | Stock firmware | After the fix |
|---|---:|---:|
| Recording time | 5.097 s | 5.223 s |
| Samples | 1,984 | 8,349 |
| Samples per second | 389.08 | 1,598.35 |

You can check the figures against the [raw recordings and analysis script](evidence/accelerometer/README.md). The small wrinkle in the arithmetic is that 1,984 readings have 1,983 intervals between them. Divide that interval count by the time between the first and last readings to get the average sampling rate.

When I ran `SHAPER_CALIBRATE` again, Klipper recommended different filter frequencies. The X-axis recommendation went from 68.8 to 94.4 Hz and Y from 42.2 to 50.8 Hz. I hadn’t changed anything mechanical.

**The fourfold improvement was in the sampling rate.** It would take a controlled print comparison to establish how much difference that makes to the finish. And your printer may need quite different filter settings.

[Measurements and calibration F01](docs/01-accelerometer.md) · [Toolhead firmware procedure and recovery limitations](patches/toolhead/README.md)

## Why try 6,000 instead of 20,000?

A slicer might request gentle acceleration for an outside wall and much brisker acceleration for a travel move. One way to do that is with the G-code command `M204`. QIDI’s macro expects either a single shared value or a complete pair of print and travel values. If the slicer supplies just the print value or just the travel value, the macro tries to use a variable it never assigned.

The [replacement macro F08](docs/08-m204.md) lives in a separate configuration file. Following [pavver’s approach](docs/references.md), it accepts a lone P or T parameter. That’s a deliberate departure from standard Klipper, which ignores either parameter on its own. Given both, the macro takes the lower value. On my Q2, `M204 P3000 T5000` set acceleration to 3,000 mm/s² as expected.

That left a separate question. How high should the slicer be allowed to go? The new calibration suggested about 6,400 mm/s² for X and 7,600 for Y. I tried a ceiling of 6,000 mm/s² in place of the original 20,000. When I asked for 10,000 through the macro, Klipper reported 6,000. Other commands can set acceleration directly and bypass the macro.

The operator later reported that a Voron cube looked worse than the earlier post-toolhead-fix print. The existing G-code contains 320 requests for 10,000 mm/s², which the new macro caps at 6,000. Whether those requests apply to extrusion or travel is still unknown. Cooling hardware also changed in the meantime. No cause has been established. [Follow-up evidence](docs/08-m204.md#follow-up-print-observation)

The motors stayed still throughout these console tests. To find out what the lower limit costs in print time and whether it produces cleaner corners, I still need to print the same job both ways. You can fix the macro and keep your existing acceleration limit.

### Measure again before reverting patches

On 18 December six stationary captures still showed roughly 1598 samples per second. X noise was intermittently elevated, with no established cause. Two independent X spectra peak at 51.5 Hz; the Y peak is 49.9 Hz. MZV at 52.8 Hz on X and 50.0 Hz on Y was retained on the test machine and verified after restart, with the acceleration ceiling unchanged at 6000 mm/s².

The operator recovered all three Voron cubes and judged the differences marginal, including a slight groove before and after the recessed logo. This does not establish F13 or the previous input shaper as the cause. The [measurements and limitations](evidence/recalibration/README.md) are recorded separately. These frequencies belong to this particular machine.

## Nine points for a cube

Before printing, the Q2 probes the bed to build a height map, or *bed mesh*. The printer uses that map to compensate for small variations in bed height as it lays down the first layer. Even in adaptive mode, the factory configuration on my Q2 called for at least 24 probe points and covered the full Y travel for a small cube in the middle of the bed.

Klipper’s built-in adaptive routine got by with nine points apiece for two centrally placed test objects. Both prints completed. That’s 62.5% fewer probe points, though the saving in total startup time will be a different figure.

The catch is at the front of the bed. Depending on the startup sequence, the nozzle may draw a purge line there to get the filament flowing. A tight mesh around the cube can miss that line entirely. It’s easy to overlook what the printer does before the first layer if you only check the model in the slicer preview. **If you’re unsure where the nozzle goes during startup, keep the larger mesh.**

After one of those prints, Fluidd prompted me to save the configuration and restart. I compared the height readings with the configuration file on disk. Every value was already there. QIDI’s save routine writes the file without restarting Klipper, leaving the internal list of pending changes untouched.

An experimental patch clears just the relevant mesh entry after a successful save. Other unsaved changes remain visible. It passed the offline tests. I still need to check the result after another print and establish whether the original QIDI probing sequence triggers the same misleading prompt.

[Adaptive probing F04](docs/04-adaptive-mesh.md) · [Pending configuration changes F05](docs/05-save-config.md)

### When the printer has to repeat a measurement

There is another bug in the Python probing routine. When samples exceed the configured tolerance, the stock code resets the retry counter on the first retry. Persistently rejected sample sets can therefore repeat indefinitely without reaching the configured retry limit. It also re-zeros the sensor before retracting. Inspired by Q2 Tweaked, [fix F13](patches/probe/README.md) keeps the counter and moves the zero call after the retract. The measurement parameters remain unchanged.

The Q2 homed and probed normally after the change. Twenty measurements at the same spot had a range of 11.25 µm and a standard deviation of about 2.5 µm. That is a useful indication of repeatability in this particular test, not of absolute accuracy or an improvement caused by the patch. Ten offline tests cover the logic, including the corrected retry path. No physical probe fault was deliberately induced. A full mesh after the change remains untested. [Measurements and limitations](evidence/probe/README.md)

## The Box says no and yes at the same time

When I tried to set the QIDI Box to 45 °C in Fluidd, the input field turned red and offered the cryptic hint “Min or 0”. The current temperature was right there on the screen. How could Fluidd display the reading yet have trouble with the target?

The two numbers take different routes. The temperature reading comes from the running printer. To check a proposed target, Fluidd also needs the heater configuration. QIDI builds that configuration at startup from the settings for the attached Box. In the process, the software kept a separate record of the settings it had read for the Box heater. The temperature limits never made it into the central record that Moonraker exposes to clients.

[The first fix, F10](patches/box/README.md#f10), lets the heater record its settings in the shared list. A useful lead came from [muchak1994-lpg in QIDI issue 23](https://github.com/QIDITECH/QIDI_Q2/issues/23). That explained the visible problem. Reading through the heater code turned up another one. While the browser was overly restrictive, the printer itself was too permissive.

The Box had two upper limits. The configured sensor range extended to 100 °C, while the maximum target was 90 °C. It makes sense for a sensor to be able to report temperatures above the intended operating range. But the generic heater code used that higher sensor limit to decide which heating requests to accept. In the command path I examined, only the print chamber got the additional check against its target limits.

In an offline test with the original files, the software accepted targets above the configured target ceiling. [F11](patches/box/README.md#f11) checks both ranges for numbered Box heaters. **The 90 °C figure comes from the configuration. It is not a recommended drying temperature.** If the printer rejects a new request, the previous target remains active. To switch the heater off, explicitly set the target to zero.

With both fixes installed on my Q2, Fluidd accepted 40 °C and reported 100% requested heater power. Setting the target back to zero worked too. I kept boundary cases in the [12 offline tests](patches/box/test_offline.py). I haven’t tested a full drying cycle or verified every protective function.

### Bringing the Box back to the dashboard

Although the bundled Fluidd no longer exposes the filament page, Moonraker still supplies Box and material data. F17 uses the existing Vuex state and adds a native dashboard card. The large vendor JavaScript bundle is untouched; a separate helper is loaded by a small change to the HTML entry point.

Version 0.2 restored the display, 0.3 added manual RFID reading, and 0.4 added material and color editing from the four local nozzle-specific catalogs. Changing manufacturer clears the material selection. Writing requires an explicit Save; no automatic retry occurs. The UI checks idle state and confirms changes against the printer's reported data.

Version 0.5 added Load and Unload, invoking only the original QIDI commands. Heating, cutting, transport and wiping remain under firmware control. The first test exposed another problem: after a successful firmware flow, the UI stayed locked because Fluidd received only selected fields of the nested task object. Version 0.5.2 retrieves the full status through the local Moonraker interface and releases the lock only after confirmed completion. The operator reported that a repeat load/unload cycle worked without reloading the page. Version 0.5.3 additionally requires the local API, WebSocket, active instance and connection identity to agree; a detected connection change during a pending request retains the lock. Offline tested only.

The card, RFID operation and material editor have been tried on one Q2. A completed RFID operation is not proof of a successful tag read. External spool writes, persistence after material changes and touchscreen synchronization remain unverified. Eject, failure cases and multi-Box motion have not been validated. [F17 preview, source and installation details](patches/fluidd/README.md).

### When filament feed stops but printing continues

An invalid motor name in the PAUSE macro was observed alongside a wrapping-filament warning. [F18](patches/pause/README.md) changes only the motor name; offline checks passed and installation was confirmed, but the corrected pause sequence has not been tested on hardware. A later PLA+ print lost extrusion without pausing. The extracted filament was wavy and marked by gear teeth. Similar incidents have been reported by other Q2 owners. [F19](docs/19-box-sync.md) investigates the Box feed, buffer, mechanical resistance and hotend cooling independently. A monitored XYZ cube from the same Box slot completed cleanly at 210 °C with the lid removed. Temperature and cooling effects were not isolated; the cause remains unresolved and there is no F19 fix.

## Which chip are we measuring?

Two lines of configuration brought the Linux processor’s temperature into Fluidd. In a spot check, Linux and Klipper both reported 32.6 °C. The microcontroller on the toolhead also returned a reading, around 22.5 °C. That’s useful for tracking how warm the chip gets. A separate sensor measures the nozzle temperature.

Trying the same thing on the mainboard stopped the printer from starting up. Klipper tried to calculate a slope from two calibration readings. They were identical, so the driver divided by zero and aborted startup. The log recorded neither the raw values nor why they matched. There’s too little evidence to blame the chip.

Restoring the previous configuration brought the Q2 back up. The [temperature monitoring file](patches/klipper/q2_temperatures.cfg) therefore includes only the two sensors that worked. I also left the mainboard fan controls alone. The software reported a full-speed command but had no RPM reading to confirm how fast the fan was actually turning. Whether changing the control logic would improve cooling under load remains an open question.

[Temperature readings and startup failure F09](docs/09-electronics.md)

## Another attempt every 18 seconds

One service on the Linux board restarted 42 times in a single session. The AI vision application failed while loading a component of NumPy, a numerical computing library. The service manager waited 15 seconds and tried again. Allowing for startup time, that came to roughly one failed attempt every 18 seconds.

The application bundles its own Python environment. The NumPy and OpenCV directories I inspected were missing the compiled libraries. Reinstalling Debian’s NumPy package might never touch the copy the application uses. I disabled the failing service on my Q2. That stopped the restart loop and left AI detection unavailable. I still need to check the impact on recording and time-lapse features.

A second service failed while trying to install a graphics package. Earlier in the startup script, it had switched the root filesystem to synchronous writes. The flag marking a completed first boot was missing, and the filesystem stayed in synchronous mode.

Switching back to buffered writes gave Linux a chance to combine write requests. In two one-minute snapshots, the number of completed writes fell from 461 to 162. The workloads weren’t identical, and the operating system’s counters can’t tell us how often the flash memory was physically written. A sudden power cut can cost you data still waiting in a buffer. I haven’t tested print recovery after a power failure with this change in place.

There’s another trap if you’re looking to save disk space. A single day’s Klipper log occupied 91 MiB. Capping the Linux system journal at 64 MiB won’t save a single byte of that file. Klipper writes it separately. I also experimented with distributing services and hardware interrupts across the four processor cores. I have yet to measure a performance gain.

[AI vision F02](docs/02-algo-app.md) · [Startup script and filesystem F03](docs/03-rockchip.md) · [Linux tuning F07](docs/07-host-tuning.md)

## How switching off a beep could cost you your settings

It takes a single zero to turn off the beep. To save that zero, Klipper rewrites the entire variables file, which also holds details about the filament slots in the Box. The risky part happens before the first byte goes out. Opening the existing file for writing immediately cuts its length to zero. If the next step fails, you lose settings you never meant to touch. An injected write error reproduced exactly that in the offline test.

[Fix F12](patches/variables/README.md) builds on an idea from the Q2 Tweaked community project. Klipper writes a temporary file in the same directory, flushes it to storage and replaces the old file in a single operation. It then syncs the directory. If the bytes already match, it skips the replacement. A lock also keeps overlapping updates in the same Klipper instance from overwriting one another.

I used the beep setting to check the result on my Q2. Switching it from zero to one changed just that line. Switching it back restored all 1,873 bytes of the backup. One detail remains unexplained. When the service started earlier, the modification time changed even though the contents matched. I haven’t tested an actual power cut.


## When the Z offset gets lost

At print start, QIDI temporarily sets the G-code Z offset to zero and loads the stored value later. A cancellation in between can cause the save macro to persist the temporary zero instead. Based on Q2 Tweaked, [fix F15](patches/z-offset/README.md) marks temporary offsets so the save macro ignores them. An intentionally set zero remains valid. Saving and restoring G-code state also retains that marker.

On the test printer, the existing offset was zero. We checked the flag transitions and state restoration without moving the toolhead. Fourteen offline tests also cover the original failure case. Preservation of a nonzero stored offset during an actual print cancellation has not yet been verified on hardware.

## When the log switches to Chinese

Some QIDI additions to Klipper and Moonraker still emit Chinese messages in otherwise English consoles and logs. The optional [L localization patches](patches/localization/README.md) translate selected human-readable messages in two stages. The test Q2 with F13 and F15 restarted successfully and emitted the new English messages. Compiled modules, protocol values and potentially machine-readable recovery messages are left alone. This is a convenience change, not a print-quality fix; full post-patch print testing remains outstanding.

## How local is LAN mode?

As soon as I switched to LAN mode, the MQTT connection to the manufacturer disappeared. Had I stopped looking there, I’d probably have been satisfied. After a reboot, the Q2 connected to `us-mqtt.qidimaker.com` on port 8883 again. The connection alone doesn’t tell us what data passed over it.

If you want to run the printer entirely on your local network, you can monitor and restrict outbound connections at the router for both IPv4 and IPv6. That may affect cloud features and updates. On my Q2, I also disabled network access through the Android Debug Bridge and several unused remote access services. Before closing off any route into the printer, make sure you have another way back in.

I couldn’t check reports of the Ethernet hardware address changing on earlier firmware versions. The printer had no wired connection during the investigation.

[Network findings F06](docs/06-network.md)

## What’s worth checking on your Q2?

The most useful first checks leave the printer untouched. A short accelerometer recording will tell you whether the sampling rate matches the setting. The vision service’s restart counter will tell you whether to dig into its error log. And if you’re curious about LAN mode, take another look at your router’s connection list after the next reboot.

Rewriting the toolhead firmware is a much bigger step. A matching version number alone won’t establish compatibility. After flashing my Q2, I read back the modified application and verified that the bootloader was unchanged. I haven’t taken the printer all the way back to factory condition. Without a verified backup stored off the printer and a reliable way to recover it, I’d stick to measuring.

The [individual fixes and experiments](patches/README.md) carry different risks. Before making a change, compare your machine with the [test setup](docs/baseline.md) and check [what’s actually been tested](docs/validation.md). Make changes only when the printer is cold and idle. After a firmware update, check which problems remain and which local changes the update has overwritten.

If you’d like ChatGPT, Claude or another assistant to walk you through the checks, give it the repository link and try this prompt.

> Read [AGENTS.md](AGENTS.md) first. Help me check my QIDI Q2 in English. Explain one step at a time and wait for my results. Start with read-only checks. Tell me which findings apply to my machine and what’s still uncertain. Ask before making any change.

The [sources and community projects](docs/references.md) and [measurement data](evidence/README.md) are public. This project is independent of QIDI.
