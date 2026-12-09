# Two-Window Sensor (one ESP32, two reed switches)

One battery-powered device that watches **two windows**. Each window has its own reed switch, and both show up in Home Assistant as separate sensors, together with the battery voltage.

This is the follow-on to the single [door sensor](../README.md). It uses **ESPHome** firmware, not the Arduino firmware of the single sensor.

## Status

| Part | State |
|---|---|
| Two reed switches read separately | Working on the bench (ESP32 DevKit) |
| Battery voltage reading | Working, calibrated on the test board |
| Wi-Fi, web page, Home Assistant API | Working |
| Firmware update over Wi-Fi | Working |
| Deep sleep and wake on either window | **Not done yet** |
| Move to ESP32-C3 Super Mini | **Not done yet** |
| Printed case with lid latches | Designed, **not yet proven in print** |

The current firmware stays awake all the time. It is a test build: on a battery it lasts about a day.

## Parts

| Part | Qty | Notes |
|---|---|---|
| ESP32 DevKit (bench test) or ESP32-C3 Super Mini (final) | 1 | The C3 is the one for the battery build |
| MC-38 magnetic reed switch with magnet | 2 | One per window |
| 18650 Li-ion cell and holder | 1 | |
| TP4056 USB-C charger module | 1 | |
| 1 MΩ resistor | 2 | Battery voltage divider |
| 0.1 µF ceramic capacitor (marked 104) | 1 | Steadies the battery reading |
| 2-core alarm cable, 7/0.2 | as needed | From the case to the second window |
| 1N5819 diode | 1, optional | Lets USB and battery be connected together safely |

## Circuit

### ESP32 DevKit (bench test)

![Circuit for the ESP32 DevKit](docs/circuit-esp32-devkit.svg)

### ESP32-C3 Super Mini (final build)

![Circuit for the ESP32-C3 Super Mini](docs/circuit-esp32-c3-mini.svg)

### Wiring table

| Connection | ESP32 DevKit | ESP32-C3 Super Mini |
|---|---|---|
| Battery holder + / − | TP4056 **B+** / **B−** | same |
| TP4056 **OUT+** | **VIN** | **5V** |
| TP4056 **OUT−** | **GND** | **G** |
| Window 1 reed switch | **D32** and GND | pin **3** and G |
| Window 2 reed switch | **D33** and GND | pin **4** and G |
| 1 MΩ resistor | VIN to **D34** | 5V to pin **0** |
| 1 MΩ resistor | D34 to GND | pin 0 to G |
| 0.1 µF capacitor (104) | D34 to GND | pin 0 to G |

Notes:

- A reed switch has no polarity. Either wire can go to ground.
- The 104 capacitor has no polarity either.
- No resistors are needed on the reed switches. The firmware turns on the chip's internal pull-ups.
- On the DevKit, only certain pins can wake the chip from sleep. D32 and D33 are two of them, which is why they are used.
- **Never connect the battery to the 3V3 pin.** A full cell is 4.2 V, which is above that pin's limit.

## Safety

- **Do not plug a USB cable into the ESP32 while the battery is connected** to VIN / 5V. USB would push 5 V back into the cell. Pull the OUT+ wire off first, or fit a 1N5819 diode in the OUT+ wire with the stripe toward the ESP32.
- Charge only through the TP4056's USB port.
- Keep the bare legs of the two resistors apart, except where they join at the measuring pin. The 5V leg touching the ground leg is a direct short across the battery.

## How the battery reading works

The two 1 MΩ resistors halve the battery voltage so the ESP32 can measure it safely. The firmware doubles the number again.

The ESP32's voltage measurement is not accurate out of the box, so it is corrected in firmware:

1. Move the top resistor from VIN to the **3V3** pin, which is a known 3.30 V.
2. Read what the firmware reports. On the test board it showed 3.50 V.
3. Correction = 3.30 ÷ 3.50 = **0.943**. The firmware multiplies by 2.0 × 0.943 = **1.886**.
4. Move the resistor back to VIN.

Repeat this for any new board, because each chip differs slightly.

Percentage scale used: 4.20 V = 100 %, 3.30 V = 0 %. It is a straight-line scale, so treat it as a rough guide.

Things that affect the reading:

- **Charger plugged in:** the reading shows the charging voltage (about 4.1 to 4.2 V), so it looks nearly full. Unplug and wait a minute for the true level.
- **No 104 capacitor:** the value wobbles by about 0.05 V.

## Firmware

Files are in [`firmware/`](firmware/).

| File | Purpose |
|---|---|
| `two-window-test.yaml` | ESPHome config for the ESP32 DevKit |
| `secrets.example.yaml` | Template for Wi-Fi details |

### Flash it

Tested with ESPHome 2026.6.5.

```
cd firmware
copy secrets.example.yaml secrets.yaml      (then edit secrets.yaml)
esphome run two-window-test.yaml --device COM4
```

The first build downloads the toolchain and takes a long time. Later builds take a minute or two.

After the first flash, updates can go over Wi-Fi:

```
esphome run two-window-test.yaml --device <ip-address-of-the-board>
```

Wi-Fi must be a **2.4 GHz** network. The ESP32 cannot see 5 GHz.

### What the firmware does

- Reports **Window 1** and **Window 2** as open or closed.
- Reports **Battery Voltage**, as the middle value of 15 readings, every 5 seconds.
- Blue LED on the board: **on** when any window is open, **off** when both are closed. This allows testing with no computer.
- Hosts a small web page at `http://<ip-address-of-the-board>` showing all values live.
- Accepts firmware updates over Wi-Fi.

### Add it to Home Assistant

1. **Settings → Devices & services**.
2. If a card says **two-window-test** was discovered, click **Configure**, then **Submit**.
3. Otherwise click **Add integration**, choose **ESPHome**, and enter the board's IP address with port **6053**.

Home Assistant in Docker often cannot discover devices automatically, so step 3 is the usual route.

## Bench test

1. Wire the two reed switches and power the board from USB (battery disconnected).
2. With both magnets away, the blue LED is on.
3. Bring a magnet to reed switch 1 only: the LED stays on.
4. Bring the second magnet to reed switch 2: the LED goes off.
5. Pull either magnet away: the LED comes back on.

If the LED never goes off with both magnets in place, one switch is not making contact. Check its signal wire and its ground wire.

## 3D-printed parts

Files are in [`3d-models/`](3d-models/). The case is for the **ESP32-C3 Super Mini**. The DevKit does not fit.

| File | What it is |
|---|---|
| `door_sensor_latch_base.stl` | Case base, 124 × 26 × 24 mm, with cable exit and latch windows |
| `door_sensor_latch_lid.stl` | Lid with four solid latch blocks |
| `door_sensor_latch_test_base.stl`, `door_sensor_latch_test_lid.stl` | 20 mm test slices of the latch. **Print these first** |
| `door_sensor_lid_clip.stl` | Optional separate band that clips around the closed case |
| `cable_clip_test_set.stl` | Tight ring clips for the alarm cable, six sizes (2.5 to 5.0 mm) |
| `cable_clip_universal.stl`, `cable_clip_universal_x12.stl` | Loose hook clip for cable 2.5 to 4.5 mm, single and plate of 12 |
| `*.py` | The scripts that generate the models (Python, `manifold3d` + `trimesh`) |

### Cable exit

The cable to the second window leaves through a 4 mm channel in the top edge of the USB-C end. Lay the cable in, then press the lid on. The lid closes the top of the channel.

![Cable exit position](docs/cable-exit.png)

### Lid latches

Each latch is a solid 2.2 mm block on the lid with a small wedge. The wedge clicks into a window in the base wall. The side wall of the base flexes slightly to let it past. Nothing thin has to bend.

![Lid latch cross-section](docs/case-latch.png)

An earlier version used thin 1 mm loops that snapped over bumps. Those cracked in PLA and were dropped.

### Cable clips

![Universal cable clip](docs/cable-clip-universal.png)

![Ring cable clips](docs/cable-clip-ring.png)

The clips print lying on their side, so the layers run around the springy part. That is what stops them snapping.

### Print settings

- Base: open side up. Lid: outside face down. Clips: as loaded, do not rotate.
- No supports.
- 0.2 mm layers, 3 wall loops.
- PETG preferred. For PLA, print at 225 to 230 °C with the fan at 70 to 80 % for stronger layers.

### Not yet verified

- The latch has not been proven in print. Print the two test slices first.
- The battery holder pocket uses the seller's dimensions. The first printed base was tight on the holder.
- The cable channel assumes a 4 mm cable.

## Known issues and next steps

- **DevKit on battery:** its regulator needs more voltage than a partly used cell gives, so the board can keep restarting as the battery drops. Use the C3 Super Mini for the battery build.
- **Add deep sleep** with wake on either window, then move the config to the C3 (pins 3, 4 and 0).
- **Fit the 104 capacitor** on the battery reading.
- **Optional motion sensing:** an AM312 mini PIR on 3V3, G and one wake pin.
