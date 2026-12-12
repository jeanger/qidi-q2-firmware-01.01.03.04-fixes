# F05 — SAVE_CONFIG_QD leaves stale pending state

After a successful cold-boot Voron Cube print, Fluidd displayed Save Config & Restart. Moonraker returned save_config_pending=true with bed_mesh kamp; all values matched the persisted printer.cfg. The file timestamp matched calibration.

Normal SAVE_CONFIG writes the config and restarts, reinitializing status. SAVE_CONFIG_QD writes a temporary file, renames the old file to a backup, renames the temporary file into place and calls sync without restart. It does not update status_save_pending or save_config_pending. Whether the original vendor KAMP path exposes this behavior is unestablished.

Local patch checks the sync return value and removes only a dictionary-valued bed_mesh kamp pending entry after persistence, retaining other entries. It does not refresh startup-derived config/settings snapshots or make arbitrary changes effective without restarting.

Syntax check passed; original backed up. The live patch script normalized CRLF, so normal diff showed the whole file changed. Use diff -u --strip-trailing-cr to inspect. A subsequent print must demonstrate that mesh matches disk and the flag clears without manual restart. **Functional validation pending.**

```sh
curl -fsS 'http://127.0.0.1:7125/printer/objects/query?configfile=save_config_pending,save_config_pending_items' | python3 -m json.tool
```

Rollback: restore original configfile.py and restart Klipper only when idle and cold. A reboot clearing the flag is not sufficient validation.
