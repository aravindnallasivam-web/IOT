# Door Sensor: Maintenance & Update Guide

This guide is for **anyone, human or AI assistant,** who needs to update, re-flash or troubleshoot the ESP32-C3 door sensor. Follow it step by step. It records everything that was learned while building and fixing it.

> **AI assistants:** read this whole file first. Run the commands yourself on the user's Windows PC (PowerShell). Never print, paste or commit passwords. Keep messages to the user short and plain: say what you're doing and what they need to do next.

---

## 1. Current setup (update this table when something changes)

| Item | Value |
|---|---|
| Sensor in use | `door_9968a8`, named **"Terrace Door"** (MAC 9c:cc:01:99:68:a8) |
| Firmware on the sensor | **v1.0.2** (installed 2026-12-10) |
| Second sensor | `door_8e0d60`, named **"Guest Bedroom Balcony Door"** (MAC ac:a2:6a:8e:0d:60). **Two-door** board: switch 1 on GPIO3, switch 2 on GPIO4, battery divider on GPIO0. Firmware **v1.1.0** (installed 2026-12-12). See [two-window/README.md](two-window/README.md) |
| Second sensor's build folder | `C:\Users\aravind.CLAYSYS\Documents\Arduino\balcony_door\door_sensor_fw\` (its own `secrets.h` with the two-door lines). **Never flash this build onto a one-door sensor** |
| Firmware source in git | **v1.1.0**: one source for one-door and two-door boards. Not yet run on the Terrace Door |
| Sensor IP | DHCP, last seen 192.168.0.149 (also reported in MQTT `tele`) |
| Wi-Fi | "Ilan House" (2.4 GHz) |
| Home Assistant + Mosquitto | Docker on the **Mac at 192.168.0.111** (HA 8123, MQTT 1883), MQTT user `Aravind` |
| Main PC (Windows) | Has `arduino-cli`, the ESP32 core 4.0.0, Python 3.11 with `paho-mqtt` and `pyserial` |
| **Real `secrets.h`** | `C:\Users\aravind.CLAYSYS\Documents\Arduino\door_sensor_fw\secrets.h` (main PC only, **never in git**) |
| Working firmware copy | `C:\Users\aravind.CLAYSYS\Documents\Arduino\door_sensor_fw\` |
| Git clone on main PC | `C:\Users\aravind.CLAYSYS\Documents\IOT` (other machines may have it elsewhere) |
| Board FQBN | `esp32:esp32:esp32c3:CDCOnBoot=cdc` |
| Admin (OTA page) login | user `admin`, password `doorsensor` (default; changeable on the setup page) |

---

> Adding another sensor? See [ADD_NEW_DEVICE.md](ADD_NEW_DEVICE.md) (steps, all URLs, alerts).

## 2. The one rule that matters

**Build the firmware with the real `secrets.h`.**

The Wi-Fi and MQTT passwords are compiled into the firmware from `secrets.h`. A build made without it, or with the blank `secrets.example.h`, gives a sensor that can't connect. It then boots into its setup network (blue LED blinking), sends nothing, and Home Assistant keeps showing the old state. **This exact mistake happened once (2026-12-10).** The only fix was a USB re-flash.

Before every build, check the settings with:

```powershell
python door-sensor\dashboard\secrets_util.py
```

It must show both passwords with a non-zero length. If you build from the git clone, copy the real `secrets.h` into `door-sensor\firmware\door_sensor_fw\` first. It's git-ignored, so it won't be committed.

---

## 3. Normal update: over Wi-Fi (no USB, sensor can stay in its case)

1. **Make the code change** in `door_sensor_fw.ino` and bump `FW_VERSION`, for example to `"1.0.3"`.
2. **Build.** It takes 3â€“8 minutes on the main PC, so be patient and poll:
   ```powershell
   cd C:\Users\aravind.CLAYSYS\Documents\Arduino\door_sensor_fw
   arduino-cli compile --fqbn "esp32:esp32:esp32c3:CDCOnBoot=cdc" --export-binaries .
   ```
   The file to upload is `build\esp32.esp32.esp32c3\door_sensor_fw.ino.bin`, not the `merged` or `bootloader` file.
3. **Run the updater** (from `door-sensor\dashboard\` in the git clone):
   ```powershell
   python ota_update.py door_9968a8
   ```
   It finds the newest built `.bin`, puts the sensor in maintenance mode, then asks:
   **"Open and close the door once."** The user does that, or presses **Maintenance mode** in Home Assistant. The script uploads the file and waits for the sensor to report the new version.
4. **Check:** `python mqtt_peek.py 10` should show `"fw":"<new version>"` in `doorsensor/door_9968a8/tele`.
5. **Sync to git** (section 7).

The manual way, if the script can't be used: publish `maintenance` (retained) to `doorsensor/door_9968a8/cmd`, wake the sensor, then either open `http://<sensor-ip>/update` in a browser (log in as admin, choose the `.bin`) or use curl. **curl needs the Origin header**, otherwise you get 401:
```powershell
curl.exe -u admin:doorsensor -H "Origin: http://<sensor-ip>" -F "update=@door_sensor_fw.ino.bin" http://<sensor-ip>/update
```

---

## 4. Fallback: update over USB

Use this when the sensor isn't connecting (blinking LED, no MQTT reports) or the Wi-Fi update failed.

1. **Disconnect the battery.** Plug the **ESP32-C3's own USB-C port** into the PC, not the TP4056 charger port. Use a data cable.
2. **Flashing mode:** hold **BOOT**, tap **RESET**, release BOOT. The board appears as a COM port (it has been **COM7** and **COM10**):
   ```powershell
   arduino-cli board list
   ```
3. **Upload** (build first if needed):
   ```powershell
   arduino-cli upload -p COM10 --fqbn "esp32:esp32:esp32c3:CDCOnBoot=cdc,UploadSpeed=115200" .
   ```
4. **Start the firmware.** Use watchdog reset; an RTS reset leaves the board stuck in download mode:
   ```powershell
   & "$env:LOCALAPPDATA\Arduino15\packages\esp32\tools\esptool_py\5.3.1\esptool.exe" --port COM10 --after watchdog-reset chip-id
   ```
5. **Watch the log:**
   ```powershell
   python door-sensor\dashboard\serial_log.py COM10 30
   ```
   Good output: `WiFi ok in ~2000 ms` â†’ `Published door OPEN/CLOSED` â†’ `Sleeping 21600 s`.

---

## 5. Troubleshooting (things that actually happened)

| Symptom | Cause | Fix |
|---|---|---|
| Blue LED blinks slowly, HA stuck on old state | No or wrong Wi-Fi/MQTT settings in the build â†’ setup portal | Rebuild with the real `secrets.h`, then flash over USB (section 4) |
| Log says `No configuration yet` | Firmware built with an empty `secrets.h` | Same as above |
| Log says `Could not find homeassistant.local` | mDNS doesn't work on this network | Use the broker IP (`192.168.0.111`) in `SECRET_MQTT_HOST` |
| PC doesn't see the board at all, even in BOOT mode | Charge-only cable, or plugged into the TP4056 port | Use a data cable in the ESP32-C3's own port; try another PC port |
| COM port disappears every few seconds | Normal: USB switches off in deep sleep | Use BOOT + RESET to keep it in flashing mode |
| Wi-Fi upload returns **401 Unauthorized** although the login is right | ESP32 core 4.x update page needs an `Origin` header matching the sensor (CSRF check) | `ota_update.py` sends it; with curl add `-H "Origin: http://<sensor-ip>"` |
| After a Wi-Fi update the sensor stays silent (seen while also on USB) | Software restart didn't start the new firmware | Press RESET, or `esptool ... --after watchdog-reset chip-id` |
| Upload error `ClearCommError ... PermissionError(13)` | USB glitch on first connect | Just run the upload again |
| Upload error `could not open port ... busy` | Another program (serial logger, monitor) has the port | Stop it, then retry |
| After flashing, nothing prints and the board stays connected | Stuck in download mode after an RTS reset | Use `esptool ... --after watchdog-reset chip-id` |
| Door changes don't wake the sensor | Pull-up lost in deep sleep (fixed in v1.0.1) | Keep the `gpio_hold_en` / `gpio_sleep_set_pull_mode` code in `goSleep()` |
| Always reads OPEN | Reed switch wire loose or not on GPIO3/GND | Check the solder; test with `door_test` sketch |
| Wi-Fi unreliable | Super Mini antenna issue | Keep `WiFi.setTxPower(WIFI_POWER_8_5dBm)` |
| HA shows "Unavailable" | No report for 7 h (v1.0.2+): battery dead or sensor broken | Charge or replace the battery, check over USB |
| Old/duplicate device in HA | Old chip still has retained MQTT topics | `python remove_sensor.py door_<id>` |
| Two devices with the same name | Each chip gets its ID from its MAC | Set `SECRET_DEVICE_NAME` per chip before flashing |

Handy checks:

```powershell
python door-sensor\dashboard\mqtt_peek.py 10      # what the broker has for every sensor
python door-sensor\dashboard\find_ha.py 192.168.0. # find HA / MQTT on the network
python door-sensor\dashboard\mqtt_check.py        # test MQTT login, write dashboard config
```

---

## 6. Common tasks

| Task | How |
|---|---|
| Change the Wi-Fi password | **Before** changing the router: update `secrets.h` â†’ build â†’ `ota_update.py`. If it's already changed: replug the battery, join `DoorSensor-xxxxxx` (password `doorsensor`), open http://192.168.4.1 and enter the new password |
| Add a new sensor | Set `SECRET_DEVICE_NAME` (for example "Hall Window 1") â†’ USB flash â†’ it appears in HA by itself |
| Rename a sensor | Change `SECRET_DEVICE_NAME` â†’ build â†’ `ota_update.py`. HA updates the device name; entity IDs keep the old name unless you rename them in HA (device page â†’ rename â†’ "update entity IDs") |
| Replace a broken chip | USB flash the new chip â†’ `remove_sensor.py <old id>` â†’ update the table in section 1 |
| Broker moved to a new IP | Update `SECRET_MQTT_HOST` â†’ build â†’ `ota_update.py` (do it **before** moving the broker), or use the setup portal afterwards |
| Local dashboard | `python door_dashboard.py` â†’ http://localhost:8765 |

---

## 7. Keeping git in sync

The firmware is edited in `Documents\Arduino\door_sensor_fw\` on the main PC (where `secrets.h` lives). After a successful update:

```powershell
cd C:\Users\aravind.CLAYSYS\Documents\IOT      # or wherever the clone is
git pull
copy ..\Arduino\door_sensor_fw\door_sensor_fw.ino door-sensor\firmware\door_sensor_fw\
git status                                       # must NOT list secrets.h
git commit -am "Firmware vX.Y.Z: <what changed>"
git push
```

Then update the **Current setup** table (section 1) and the **Version history** below.

---

## 8. Version history

| Version | Date | Change |
|---|---|---|
| 1.0.0 | 2026-12-01 | First production firmware: deep sleep, MQTT + HA discovery, setup portal, OTA maintenance mode |
| 1.0.1 | 2026-12-01 | Pull-up held during deep sleep (door now wakes the board); Wi-Fi TX 8.5 dBm; built-in `secrets.h` settings |
| 1.0.2 | 2026-12-10 | Renamed to "Terrace Door" (settings only, same code) via the first Wi-Fi update |
| 1.0.2 | 2026-12-10 | HA marks entities **unavailable** if there's no report for 7 h (`exp_aft`), so a dead battery no longer shows a stale state |
