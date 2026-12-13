# IOT

DIY smart-home projects built with low-cost microcontrollers, designed to run on battery for months and integrate with **Home Assistant** over **MQTT**.

## About this project

The goal is production-quality home sensors that are cheap to build, easy to set up, and fully local: no cloud services and no vendor apps. Each device:

- runs on a rechargeable 18650 cell and spends almost all its time in **deep sleep**
- reports to a local **Mosquitto** MQTT broker and shows up in **Home Assistant** automatically (MQTT discovery)
- keeps Wi-Fi and MQTT settings out of the source code (`secrets.h`, git-ignored)
- can be updated **over Wi-Fi** once it's sealed in its 3D-printed case

## Projects

| Project | Status | Description |
|---|---|---|
| [door-sensor](door-sensor/) | Working (firmware v1.0.1) | ESP32-C3 Super Mini + MC-38 reed switch. Wakes on door open/close, reports in about 2 s, then sleeps. Includes a local live dashboard and helper tools. |
| [door-sensor/two-window](door-sensor/two-window/) | Working (firmware v1.1.0) | One ESP32-C3 watching two doors or windows with two reed switches, plus battery level. Same firmware as the door sensor. Full build guide, circuit diagram, 3D-printed parts and Home Assistant setup. |

## Tech stack

- **Hardware:** ESP32-C3 Super Mini, MC-38 magnetic reed switch, 18650 Li-ion cell, TP4056 USB-C charger
- **Firmware:** Arduino (ESP32 core 4.x / ESP-IDF 6), PubSubClient
- **Home server:** Home Assistant + Mosquitto in Docker
- **Tools:** arduino-cli, esptool, Python (paho-mqtt, pyserial)

## Roadmap

- 3D-printed enclosure for the door sensor
- Battery-level monitoring (voltage divider on GPIO4)
- Push notifications for door events through the Home Assistant mobile app
- More sensors (window, motion, temperature)

## Getting started

See the [door-sensor README](door-sensor/README.md) for wiring, flashing, Home Assistant setup and the dashboard.
