# Selected SSH excerpts (11–12 December 2026)

```text
Restart=always
RestartUSec=15s
NRestarts=42
ExecMainStatus=1
ActiveState=activating
SubState=auto-restart
ModuleNotFoundError: No module named 'numpy._core._multiarray_umath'
```

After disabling: ActiveState=inactive, SubState=dead, UnitFileState=disabled.

Small cube:
```ini
[bed_mesh kamp]
points =
  0.049219, 0.064219, 0.040156
  0.081641, 0.071719, 0.059687
  0.106797, 0.115859, 0.123750
x_count = 3
y_count = 3
min_x = 115.0
max_x = 155.0
min_y = 115.0
max_y = 155.0
```

Cold-boot Voron Cube:
```ini
[bed_mesh kamp]
points =
  0.029687, 0.035781, 0.030781
  0.052109, 0.062187, 0.086406
  0.095937, 0.128828, 0.124062
x_count = 3
y_count = 3
min_x = 110.0
max_x = 160.0
min_y = 110.0
max_y = 160.0
```

Pending API entry matched the saved file (modified 2026-12-12 10:57:49 CET) but save_config_pending=true before the F05 patch was loaded.

Root mount after reboot: /dev/mmcblk0p6 ext4 rw,noatime.
Idle MCU data: bytes_invalid=0, bytes_retransmit=9 per MCU unchanged over five samples, srtt=0.001, print_stall=0.
