# Adding a New Device to Home Assistant

How to add another door/window sensor (or another ESP32 device) to Home Assistant, plus every URL and address you need.

---

## 1. Addresses & URLs

### Your home setup

| What | Address | Notes |
|---|---|---|
| **Home Assistant** | http://192.168.0.111:8123 | Runs in Docker on the Mac. The Mac must be on and awake |
| Home Assistant on the Mac itself | http://localhost:8123 | |
| **MQTT broker (Mosquitto)** | `192.168.0.111`, port `1883` | User `Aravind` (password is in `secrets.h`) |
| Local door dashboard (main PC) | http://localhost:8765 | Start with `python door-sensor/dashboard/door_dashboard.py` |
| Sensor setup page (backup) | http://192.168.4.1 | Only when the sensor shows its own Wi-Fi `DoorSensor-xxxxxx` (password `doorsensor`) |
| Sensor update page | `http://<sensor-ip>/update` | Only in maintenance mode. Login `admin` / `doorsensor` |

### Useful Home Assistant pages (add to `http://192.168.0.111:8123`)

| Page | Path | Use it to |
|---|---|---|
| Devices & services | `/config/integrations/dashboard` | See integrations, add a new one |
| MQTT integration | `/config/integrations/integration/mqtt` | See all MQTT devices (door sensors) |
| All devices | `/config/devices/dashboard` | Find, rename or delete a device |
| All entities | `/config/entities` | Rename entity IDs, hide or disable entities |
| Automations | `/config/automation/dashboard` | Alerts, for example "door opened" or "sensor unavailable" |
| Dashboards | `/config/lovelace/dashboards` | Add the sensor to a dashboard |
| Mobile app / notifications | `/config/integrations/integration/mobile_app` | Phone notifications |

### Official Home Assistant documentation

| Topic | Link |
|---|---|
| MQTT integration | https://www.home-assistant.io/integrations/mqtt/ |
| MQTT auto-discovery (how our sensors appear by themselves) | https://www.home-assistant.io/integrations/mqtt/#mqtt-discovery |
| MQTT binary sensor (door entity, `expire_after`) | https://www.home-assistant.io/integrations/binary_sensor.mqtt/ |
| ESPHome integration (two-window sensor) | https://www.home-assistant.io/integrations/esphome/ |
| Automations | https://www.home-assistant.io/docs/automation/ |
| Dashboards | https://www.home-assistant.io/dashboards/ |
| Companion app (phone notifications) | https://companion.home-assistant.io/ |

---

## 2. Add another door/window sensor (our custom firmware)

You don't add anything manually in Home Assistant. The sensor **registers itself** through MQTT discovery the first time it connects.

**What you need:** a new ESP32-C3 Super Mini, an MC-38 reed switch, an 18650 cell and a TP4056, wired as in [README.md](README.md). Remove the red power LED.

1. **Pick a name** for it, for example `Hall Window 1`. In `Documents\Arduino\door_sensor_fw\secrets.h` on the main PC, change:
   ```c
   #define SECRET_DEVICE_NAME "Hall Window 1"
   ```
   Leave the Wi-Fi and MQTT lines as they are.
2. **Check the settings** (both passwords must show a length above 0):
   ```powershell
   python C:\Users\aravind.CLAYSYS\Documents\IOT\door-sensor\dashboard\secrets_util.py
   ```
3. **Build** (3–8 minutes):
   ```powershell
   cd C:\Users\aravind.CLAYSYS\Documents\Arduino\door_sensor_fw
   arduino-cli compile --fqbn "esp32:esp32:esp32c3:CDCOnBoot=cdc" --export-binaries .
   ```
4. **Flash over USB.** A new chip has no firmware, so Wi-Fi update isn't possible yet. With the battery disconnected, plug in the ESP32-C3's own USB-C port, hold **BOOT**, tap **RESET** and release BOOT:
   ```powershell
   arduino-cli board list                      # note the COM port
   arduino-cli upload -p COM10 --fqbn "esp32:esp32:esp32c3:CDCOnBoot=cdc,UploadSpeed=115200" .
   & "$env:LOCALAPPDATA\Arduino15\packages\esp32\tools\esptool_py\5.3.1\esptool.exe" --port COM10 --after watchdog-reset chip-id
   python C:\Users\aravind.CLAYSYS\Documents\IOT\door-sensor\dashboard\serial_log.py COM10 20
   ```
   Good log: `WiFi ok` → `Published door OPEN/CLOSED` → `Sleeping`.
5. **Check Home Assistant.** Open http://192.168.0.111:8123/config/integrations/integration/mqtt. The new device (for example **Hall Window 1**) is listed with:
   - **Door** (Open/Closed), Wi-Fi signal, wake count, last wake reason, mode
   - buttons: **Maintenance mode**, **Setup portal**
6. **Note its ID** (`door_xxxxxx`, from the chip's MAC), shown in the log and in `python mqtt_peek.py 5`. Add it to the table in [MAINTENANCE.md](MAINTENANCE.md) section 1.
7. **Set the name back** in `secrets.h` (or keep it, if this is now the sensor you'll update most). The name is only used when building, so it doesn't change sensors that are already flashed.

> Every chip gets a unique ID from its MAC, so sensors never clash, even if two are given the same name by mistake.

### Two doors on one sensor

One board can watch two doors or windows: a second reed switch on GPIO4, with the battery divider moved to GPIO0. It uses the same firmware (v1.1.0 or newer) with four extra lines in `secrets.h`, and it is built in **its own folder** so its settings can't reach another sensor. Full build guide, wiring, printed parts and tests: [two-window/README.md](two-window/README.md).

After it is in Home Assistant, add it to the dashboard and the night alarm: [home-assistant/README.md](home-assistant/README.md).

### Optional: in Home Assistant

- **Rename the entity ID** (for example `binary_sensor.hall_window_1`): open the device page, rename it, and accept "update entity IDs".
- **Add it to a dashboard:** go to Overview → ⋮ → Edit dashboard → **+ Add card** → Entities. Pick the door entity.
- **Set the room or area:** device page → ✏️ → Area (for example Hall or Terrace).

---

## 3. Alerts (automations)

Create these at http://192.168.0.111:8123/config/automation/dashboard → **+ Create automation**.

**Door opened → phone notification**
- Trigger: *Entity* → `Terrace Door` → *changed to* **Open**
- Action: *Notifications* → *Send a notification via mobile_app_<your phone>* → "Terrace door opened"

**Sensor offline (dead battery / broken)**
- Trigger: *Entity* → `Terrace Door` → *changed to* **Unavailable**
- Action: notification → "Terrace door sensor is offline. Check the battery"

The phone needs the **Home Assistant Companion app** (https://companion.home-assistant.io/), logged in to `http://192.168.0.111:8123`.

---

## 4. Other device types

| Device type | How it joins Home Assistant |
|---|---|
| **Our door sensor firmware** (MQTT) | Automatic: MQTT discovery (section 2) |
| **ESPHome devices** (the early bench test of the two-window sensor used this; the finished sensor uses our MQTT firmware) | Flash with ESPHome. Home Assistant shows **"New devices discovered"** under Devices & services → click **Configure** (or Add integration → **ESPHome** → enter the device IP, port 6053) |
| Other Wi-Fi / Zigbee / commercial devices | Devices & services → **+ Add integration** → search the brand |

---

## 5. Remove or replace a device

- **Remove a sensor:** `python door-sensor\dashboard\remove_sensor.py door_xxxxxx`. It clears its MQTT data, and Home Assistant deletes the device automatically. Unplug its battery first, or it adds itself back on the next wake.
- **Replace a broken chip:** flash the new chip (section 2) with the same name, remove the old ID, then update the table in MAINTENANCE.md.

---

## 6. Troubleshooting a new device

| Problem | Check |
|---|---|
| Not in Home Assistant | Log shows `WiFi ok` and `Published`? Run `python mqtt_peek.py 10` to see if MQTT got it. Check the MQTT integration is set up in HA (broker `mosquitto`, port 1883) |
| Log says `No configuration yet` / blue LED blinking | Built without real `secrets.h`. Rebuild and re-flash |
| `WiFi failed` | 2.4 GHz network only; check the password; move closer to the router (a signal of -70 dBm or worse is weak) |
| `MQTT connect failed` | Mac asleep or Docker stopped. Open http://192.168.0.111:8123 to confirm it's up |
| PC doesn't see the board | Use a data cable in the ESP32-C3's own port; BOOT + RESET |

More in [MAINTENANCE.md](MAINTENANCE.md).
