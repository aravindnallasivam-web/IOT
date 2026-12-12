# Notes for AI assistants

This repo holds DIY home IoT projects (ESP32 + Home Assistant over MQTT).

- **Door sensor (ESP32-C3, custom Arduino firmware):** read [`door-sensor/MAINTENANCE.md`](door-sensor/MAINTENANCE.md) before changing, building or flashing anything. It has the current setup, the Wi-Fi update procedure (`ota_update.py`), the USB fallback, and a troubleshooting table.
- **Adding a new device / all URLs:** [`door-sensor/ADD_NEW_DEVICE.md`](door-sensor/ADD_NEW_DEVICE.md).
- **Two-window sensor (ESPHome):** see [`door-sensor/two-window/README.md`](door-sensor/two-window/README.md).

Rules:
1. Never commit `secrets.h`, `secrets.yaml` or `dashboard_config.json`. They hold real passwords and are git-ignored.
2. Always build door-sensor firmware with the **real** `secrets.h` (check with `python door-sensor/dashboard/secrets_util.py`). A build without it takes the sensor offline.
3. Never print or paste passwords in chat or logs.
4. The owner prefers short, plain explanations: what you're doing and what he needs to do next.
