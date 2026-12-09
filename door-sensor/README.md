# Door Sensor (ESP32-C3 + MC-38)

Battery-powered Wi-Fi door sensor. It sleeps almost all the time, wakes when the door opens **or** closes, sends the state to Home Assistant over MQTT in about 2 seconds, and goes back to sleep.


> **Updating or fixing the sensor?** Follow [MAINTENANCE.md](MAINTENANCE.md): Wi-Fi update with `dashboard/ota_update.py`, the USB fallback, troubleshooting and the current setup.

## Hardware
- ESP32-C3 Super Mini
- MC-38 magnetic reed switch
- 18650 Li-ion cell + holder
- TP4056 USB-C charger module (with protection)

| From | To |
|---|---|
| 18650 holder | TP4056 B+ / B- |
| TP4056 OUT+ / OUT- | ESP32-C3 **5V** / **GND** |
| MC-38 (two wires) | **GPIO3** and **GND** |
| *(optional)* battery divider 2 x 1 MΩ, mid-point | GPIO4 |

Tips:
- Remove the Super Mini's red power LED. It drains the battery in weeks.
- MC-38 trigger distance measured at about 1.4 cm. Mount with a gap of 8 mm or less when the door is closed.
- Unplug the battery when the board is on USB.

## Repository layout
```
door-sensor/
  firmware/
    door_sensor_fw/      production firmware (Arduino)
      door_sensor_fw.ino
      secrets.example.h  -> copy to secrets.h and fill in
    door_test/           simple USB test sketch (prints OPEN/CLOSED)
  dashboard/
    door_dashboard.py    local web dashboard (MQTT), http://localhost:8765
    serial_log.py        serial logger that reconnects across deep sleep
    find_ha.py           scans the LAN for Home Assistant / MQTT
    mqtt_check.py        tests MQTT login, fills dashboard_config.json
    remove_sensor.py     removes a sensor from MQTT / Home Assistant
    ota_update.py        one-command Wi-Fi firmware update
    mqtt_peek.py         shows what the broker has for every sensor
    secrets_util.py      finds/checks secrets.h (passwords never printed)
```

## Firmware features
- Deep sleep. Wakes on door open and close (GPIO3), plus a 6-hour heartbeat
- MQTT with Home Assistant auto-discovery: Door, Wi-Fi signal, wake count, wake reason, mode, plus battery entities if the divider is fitted
- Retained state, so Home Assistant shows the real door state while the sensor sleeps
- **Health check:** wakes every 6 h to report even if the door doesn't move. If Home Assistant hears nothing for 7 h (dead battery or broken sensor), the door shows **Unavailable** instead of a stale Open/Closed (v1.0.2)
- Settings built in through `secrets.h`. If they fail, a setup portal opens as a backup (AP `DoorSensor-xxxxxx`, password `doorsensor`, http://192.168.4.1)
- **Maintenance mode** (button in Home Assistant): the sensor stays awake for 10 minutes with a web firmware-update page at `http://<sensor-ip>/update` (user `admin`)
- Fast reconnect, debounce, retry back-off, and a final re-check before sleep so no event is lost
- Fixes for this board: pull-up held during deep sleep, and Wi-Fi TX power set to 8.5 dBm

## Build and flash
Requires [arduino-cli](https://arduino.github.io/arduino-cli/), the ESP32 core (`esp32:esp32`) and the `PubSubClient` library.

```powershell
cd door-sensor/firmware/door_sensor_fw
copy secrets.example.h secrets.h      # then edit secrets.h
arduino-cli lib install PubSubClient
arduino-cli compile --fqbn "esp32:esp32:esp32c3:CDCOnBoot=cdc" .
```

The board is usually asleep, so put it into flashing mode first: hold **BOOT**, tap **RESET**, release BOOT.

```powershell
arduino-cli upload -p COM10 --fqbn "esp32:esp32:esp32c3:CDCOnBoot=cdc,UploadSpeed=115200" .
esptool --port COM10 --after watchdog-reset chip-id     # start the firmware
python ../../dashboard/serial_log.py COM10 30          # watch the logs
```

## Home Assistant + MQTT
Run Home Assistant and Mosquitto (for example with Docker Compose) and create an MQTT user. Put the broker IP, user and password in `secrets.h`. The sensor appears under **Settings → Devices & services → MQTT**.

MQTT topics (base `doorsensor/door_<mac6>`):
- `/door`: `OPEN` / `CLOSED` (retained)
- `/tele`: JSON `{rssi, wakes, reason, fw, ip, v, pct}`
- `/mode`: `sleeping` | `maintenance` | `setup`
- `/cmd`: `maintenance` | `setup`

## Local dashboard
```powershell
cd door-sensor/dashboard
pip install paho-mqtt pyserial
copy dashboard_config.example.json dashboard_config.json   # or: python mqtt_check.py
python door_dashboard.py
```
Open http://localhost:8765. It refreshes every 2 seconds and shows every sensor and an event log.

## Changing the Wi-Fi password
1. **Before changing the router:** update `secrets.h`, press **Maintenance mode** in Home Assistant, open or close the door, then upload the new `.bin` at `http://<sensor-ip>/update`.
2. **After changing the router:** unplug the battery and plug it back in. Then join `DoorSensor-xxxxxx` and enter the new password at http://192.168.4.1.
3. **Or USB:** BOOT + RESET, then flash.
