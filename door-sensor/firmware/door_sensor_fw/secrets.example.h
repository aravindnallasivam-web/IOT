// ===== Door sensor built-in settings =====
// Copy this file to secrets.h (same folder), fill in the blanks, then flash.
// secrets.h is git-ignored so your passwords never get committed.
// If these settings ever stop working, the sensor opens its setup page as a backup.

#define SECRET_WIFI_SSID   ""                 // your home Wi-Fi (2.4 GHz only)
#define SECRET_WIFI_PASS   ""                 // Wi-Fi password

#define SECRET_MQTT_HOST   "192.168.0.x"      // Home Assistant / Mosquitto IP (or "homeassistant.local")
#define SECRET_MQTT_PORT   1883
#define SECRET_MQTT_USER   ""                 // Mosquitto username
#define SECRET_MQTT_PASS   ""                 // Mosquitto password

#define SECRET_DEVICE_NAME "Front Door"       // name shown in Home Assistant
