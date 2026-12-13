# Two-Door Sensor (one ESP32-C3, two reed switches)

One battery-powered device that watches **two doors or windows**. Switch 1 sits inside the main case. Switch 2 sits in a small box at the end of a plug-in cable. Both show up in Home Assistant as separate door sensors, together with the battery level.

It runs the **same Arduino firmware as the single [door sensor](../README.md)** (v1.1.0 or newer), with the second switch turned on. It sleeps almost all the time and wakes when either door moves.

> **Building another one?** Follow sections 2 to 7 in order. Read [../MAINTENANCE.md](../MAINTENANCE.md) before building or flashing firmware.

## 1. Status

| Part | State |
|---|---|
| Two switches reported separately, wake on either one | Working (installed 2026-12-12) |
| Battery voltage and percentage | Working. Not yet corrected against a multimeter on this board |
| Home Assistant (MQTT discovery), maintenance mode, Wi-Fi update | Working |
| Main case base | Printed and in use |
| Magnet cases, switch box, stand | Designed and checked in the model, **not yet proven in print** |

The first unit is **"Guest Bedroom Balcony Door"**, ID `door_8e0d60`.

## 2. Parts

| Part | Qty | Notes |
|---|---|---|
| ESP32-C3 Super Mini | 1 | Remove the red power LED for longer battery life |
| MC-38 reed switch with magnet | 2 | Switch about 27.6 x 9 mm; magnet 27.6 x 8 x 8.8 mm |
| 18650 cell + holder | 1 | |
| TP4056 charger board (with protection, has OUT+ / OUT-) | 1 | |
| 1 M ohm resistor | 2 | Battery divider |
| 0.1 uF capacitor (marked 104) | 1 | Steadies the battery reading |
| 2-pin micro 2.5 mm connector pair (male + female, with wires) | 2 pairs | One pair at the main case, one at the switch box. Body 7.5 wide x 5.6 thick x 7 long |
| Flat 2-core cable, about 5.5 x 3.3 mm | as needed | Between the main case and switch 2 |
| 1N5819 diode (optional) | 1 | In OUT+ if you ever want USB in the ESP32 while the battery is connected |
| Double-sided tape, heat-shrink | | |

## 3. Wiring

Circuit diagram: [docs/circuit-esp32-c3-mini.svg](docs/circuit-esp32-c3-mini.svg)

| From | To |
|---|---|
| Battery + / - | TP4056 **B+** / **B-** |
| TP4056 **OUT+** | ESP32-C3 **5V** pin |
| TP4056 **OUT-** | ESP32-C3 **G** (ground). Use OUT-, never B- |
| Reed switch 1 | **GPIO3** and G |
| Reed switch 2 (through the cable and connectors) | **GPIO4** and G |
| 1 M ohm resistor A | 5V pin to **GPIO0** |
| 1 M ohm resistor B | **GPIO0** to G |
| 0.1 uF capacitor (104) | **GPIO0** to G |

The two resistors halve the battery voltage so the ESP32 can measure it on GPIO0. Reed switch wires have no polarity.

**Safety rules**

- Never connect the battery to the **3V3** pin.
- Charge only through the TP4056's USB port.
- Never plug USB into the ESP32 while the battery is connected, unless the 1N5819 diode is fitted in OUT+.
- Disconnect the battery before soldering or cutting wires. Cover every bare joint with heat-shrink.

**Pins differ from the one-door sensor.** On a one-door board the battery divider goes to GPIO4. On a two-door board GPIO4 is switch 2, so the divider moves to GPIO0. The firmware picks the right pin from the "two doors" setting.

## 4. Firmware

Source: [../firmware/door_sensor_fw/](../firmware/door_sensor_fw/). The same source builds both the one-door and the two-door sensor. What makes a board "two-door" is four extra lines in its `secrets.h`.

Each two-door sensor gets **its own build folder**, so its settings can never be flashed onto another sensor by mistake:

1. Make a folder for the device and copy the sketch into it. The inner folder must be called `door_sensor_fw`:
   ```powershell
   $b = "C:\Users\aravind.CLAYSYS\Documents\Arduino\<device>\door_sensor_fw"
   New-Item -ItemType Directory -Force $b
   Copy-Item C:\Users\aravind.CLAYSYS\Documents\IOT\door-sensor\firmware\door_sensor_fw\door_sensor_fw.ino $b
   Copy-Item C:\Users\aravind.CLAYSYS\Documents\Arduino\door_sensor_fw\secrets.h $b
   ```
   The first unit's folder is `Documents\Arduino\balcony_door\door_sensor_fw`.
2. In that folder's `secrets.h`, set the name and add the two-door lines. Leave the Wi-Fi and MQTT lines alone:
   ```c
   #define SECRET_DEVICE_NAME "Guest Bedroom Balcony Door"

   #define SECRET_TWO_DOORS   1          // second reed switch on GPIO4
   #define SECRET_BATT_FITTED 1          // battery divider soldered (on GPIO0)
   #define SECRET_DOOR1_NAME  "Door 1"   // switch in the main case
   #define SECRET_DOOR2_NAME  "Door 2"   // switch on the cable
   ```
3. Check the settings. Both passwords must show a length above 0:
   ```powershell
   $env:DOOR_SECRETS = "$b\secrets.h"
   python C:\Users\aravind.CLAYSYS\Documents\IOT\door-sensor\dashboard\secrets_util.py
   ```
4. Build (about 5 minutes):
   ```powershell
   cd $b
   arduino-cli compile --fqbn "esp32:esp32:esp32c3:CDCOnBoot=cdc" --export-binaries .
   ```
5. Flash over USB, with the battery disconnected. `EraseFlash=all` clears old settings on a reused chip:
   ```powershell
   arduino-cli board list          # note the COM port
   arduino-cli upload -p COM11 --fqbn "esp32:esp32:esp32c3:CDCOnBoot=cdc,UploadSpeed=115200,EraseFlash=all" .
   ```
   If the PC doesn't see the board: hold **BOOT**, tap **RESET**, release BOOT.
6. Check it arrived:
   ```powershell
   cd C:\Users\aravind.CLAYSYS\Documents\IOT\door-sensor\dashboard
   python mqtt_peek.py 12
   ```
   Look for `doorsensor/door_xxxxxx/door`, `.../door2` and a `tele` line with `"fw":"1.1.0"` and a battery voltage.

**Good to know**

- The board remembers "two doors" and "battery fitted" on its first boot. A later Wi-Fi update can't change its wiring settings by accident. To change them on purpose, use the setup portal (hold BOOT for 3 s at power-on, or press **Setup portal** in Home Assistant).
- Later updates go over Wi-Fi with `ota_update.py door_xxxxxx --bin <path to this device's .bin>`. Always pass `--bin` for a two-door sensor, because the script otherwise picks the newest build in the one-door folder.
- Battery correction: measure the battery with a multimeter, divide by what the sensor reports, and enter the result as **Battery correction** in the setup portal (1.000 = no correction).
- v1.1.0 has only been run on the two-door board. The Terrace Door (one-door) sensor is still on v1.0.2.

## 5. Home Assistant

Nothing to add by hand. The sensor registers itself over MQTT the first time it connects. The device appears with:

- **Door 1** and **Door 2** (open / closed)
- **Battery** (%), battery voltage, battery low
- Wi-Fi signal, wake count, last wake reason, mode
- Buttons: **Maintenance mode**, **Setup portal**

It reports when either door moves, and every 6 hours as a health check. After 7 hours of silence Home Assistant shows it as unavailable.

Dashboard tile and night alarm: see [../home-assistant/README.md](../home-assistant/README.md).

## 6. Printed parts

All files are in [3d-models/](3d-models/). Print at 0.2 mm, 3 walls, no supports. PETG is preferred. Cases and bases go open side up, lids flat face down, the stand with its plate on the bed.

| File | What it is | Size (mm) |
|---|---|---|
| `main_case_base.stl` | Main case: battery, boards, switch 1, connector pocket at the USB end | 124 x 26 x 24 |
| `main_case_lid.stl` | Normal lid | case closed: 25.6 tall |
| `main_case_lid_tall_5mm.stl` | Optional lid with 5 mm more room for wires | case closed: 30.6 tall |
| `main_case_gate.stl` | Small piece that holds the boards in | |
| `main_case_stand.stl` | Back plate with a rail; the case slides onto it | 80 x 26, plate 2 thick |
| `switch_box_base.stl` + `switch_box_lid.stl` | Box for switch 2, with a connector pocket | 49.2 x 12.6 x 25.9 closed |
| `magnet_case_17.3mm.stl` | Magnet case beside the main case (case on its stand) | 31.2 x 10.8 x 17.3 with lid |
| `magnet_case_15.3mm.stl` | Magnet case beside the switch box, or beside a main case without a stand | 31.2 x 10.8 x 15.3 with lid |
| `magnet_case_lid.stl` | Lid for both magnet cases, with logo and arrow | |
| `cable_clip_flat.stl`, `cable_clip_flat_x12.stl` | Stick-on clip for the flat cable; one, or twelve on a plate | |

The folder `3d-models/older-tests/` holds earlier trial parts (latch test pieces, ring clips). They are kept for reference and are not needed for a build.

The `.py` files next to them are the scripts that generate the models (`pip install manifold3d trimesh matplotlib`). Change the numbers at the top and run the script to get new STL files.

### Sizing rule for the magnet side

These parts are made for a frame where **the switch side sits 10.3 mm lower than the magnet side**.

- The part with the wire (main case, switch box) goes on the lower surface.
- The magnet case goes on the higher surface and is 10.3 mm shorter, so the tops are level.
- Inside, the magnet sits at the same real height as the switch. In the switch box this is done with a 13 mm solid floor under the switch.

| | Switch, measured from the magnet's surface | Magnet |
|---|---|---|
| Main case on its stand + 17.3 mm magnet case | 6.2 to 14.8 mm | 4.4 to 13.2 mm |
| Switch box + 15.3 mm magnet case | 2.7 to 11.5 mm | 2.4 to 11.2 mm |

For a different step, change `STEP` in the magnet case scripts and `FLOOR` in `switch_box.py`. For level surfaces, set `STEP = 0` and `FLOOR = 1.6`.

Keep the gap between a magnet case and its switch under 5 mm. The arrow on the magnet case lid points at the switch. On the main case, the arrow on the lid marks where switch 1 sits, within the first 30 mm from the USB end.

## 7. Assembly

1. Solder the circuit (section 3) and flash the firmware (section 4) before anything goes in the case.
2. Keep every wire short: just long enough to reach, plus about 1.5 cm. No wire may cross over the top of the battery, because there is only 2 mm under the normal lid. If the wires are already long, use the tall lid.
3. Main case: the connector drops into the pocket at the USB end and the lid locks it in. Switch 1 lies against the left wall.
4. Switch box: solder the switch's two wires to a connector half, lay the switch in its pocket, drop the connector into the end pocket, push the lid on.
5. Run the flat cable between the two connectors and hold it with the cable clips.
6. **Before sticking anything down**, hold each magnet case in place and check Home Assistant shows closed, and open when you move it away.

## 8. Testing and troubleshooting

**See what the sensor is reporting**

```powershell
cd C:\Users\aravind.CLAYSYS\Documents\IOT\door-sensor\dashboard
python mqtt_peek.py 30
```

**Test a switch and its cable with a multimeter**

1. Unplug the cable from the main case.
2. Set the multimeter to continuity (beep).
3. Put one probe on each pin of the cable's plug.
4. Magnet against the switch: steady beep. Magnet away: no beep.
5. With the magnet in place, wiggle the cable and each joint. If the beep cuts out, that spot is a bad connection.

| Problem | Likely cause | Fix |
|---|---|---|
| One switch works only sometimes, or always shows open | Loose connector or solder joint on that switch's cable, or the magnet is too far or not level | Multimeter test above. Re-solder, or move the magnet closer |
| Sensor woke ("door") but both doors still show open | A switch closed for a moment and let go | Same as above |
| Battery shows 0% | Below 3.3 V, the cell really is empty | Charge through the TP4056 |
| Battery shows 100% and about 5.3 V | Running from USB, not the battery | Normal |
| Battery percentage is clearly wrong | Reading not corrected for this board | Set **Battery correction** in the setup portal |
| Lid won't close | Wires over the battery | Shorten the wires or print the tall lid |
| Shows unavailable in Home Assistant | No message for 7 hours: empty or disconnected battery | Charge and reconnect. It comes back by itself |

More in [../MAINTENANCE.md](../MAINTENANCE.md).

## 9. History

The first bench version of this sensor used ESPHome on an ESP32 DevKit. That test configuration is kept in [firmware/two-window-test.yaml](firmware/two-window-test.yaml) for reference only. The finished sensor does not use it.
