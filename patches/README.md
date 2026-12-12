# Fix tools and configuration templates

Target Q2 SoC 01.01.03.04 only. Verify installed version independently; a matching staged manifest is not proof. No one-click installer. Work on offline copies first, and back up the original files outside the printer. Never modify a heating or printing unit.

## F04 / F05 — offline patch generator

```sh
python3 tools/prepare_patch.py adaptive-mesh ./gcode_macro.cfg
python3 tools/prepare_patch.py adaptive-mesh ./gcode_macro.cfg --output ./gcode_macro.cfg.patched
python3 tools/prepare_patch.py save-config ./configfile.py --output ./configfile.py.patched
python3 -m unittest discover -s tests -v
```

Without --output the generator only prints a diff. It checks exact source anchors and preserves LF/CRLF; output must be a new file. It does not check the installed firmware, access the printer or install patches. Review output, verify original hash before copying back, preserve owner and permissions. Target originals are /home/qidi/printer_data/config/klipper-macros-qd/gcode_macro.cfg and /home/qidi/klipper/klippy/configfile.py. Restart Klipper only idle/cold. Restore the corresponding original for rollback. F05 remains pending functional validation; do not install if other pending config changes are present without reviewing them.

## F02 — disable failing AI service

```sh
bash tools/mitigate_algo_app.sh
# Only after review and backup, as root on the idle printer:
bash tools/mitigate_algo_app.sh --apply
```

This checks the staged manifest, previews by default and requires explicit confirmation. It is a mitigation, not a fix for missing libraries. AI detection is unavailable afterwards; camera/timelapse regression is untested. The wrapper itself has not been tested on the printer.

## F07 — host drop-ins

See [host templates](host/README.md) and the individual preview/install helper.

## F01 — MCU

Use the original community project's documentation, linked in [F01](../docs/01-accelerometer.md). No automated flasher or binary is included. Verify exact original binary hash and bootloader compatibility, retain verified external backups and a recovery route before considering any flash.

## F03 / F06 — filesystem and network helpers

See [filesystem and network workarounds](host/network-filesystem.md) for the Rockchip/root filesystem, TCP ADB, VPN/remote services and stable Ethernet MAC scripts, plus journald. Preview before applying; all new wrappers remain untested on physical hardware.

Licensing decisions remain pending; see [LICENSING.md](../LICENSING.md).
