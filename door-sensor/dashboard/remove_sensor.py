"""Remove a door sensor from MQTT + Home Assistant by clearing its retained topics.
Usage: python remove_sensor.py door_e4cf4c"""
import re, sys, time
from pathlib import Path
import paho.mqtt.client as mqtt

dev_id = sys.argv[1]
s = (Path(__file__).resolve().parent.parent / "firmware/door_sensor_fw/secrets.h").read_text()
get = lambda k: re.search(rf'#define\s+{k}\s+"([^"]*)"', s).group(1)

found = set()
def on_message(c, u, msg):
    if msg.retain and msg.payload:
        found.add(msg.topic)

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="door-remove")
c.username_pw_set(get("SECRET_MQTT_USER"), get("SECRET_MQTT_PASS"))
c.on_message = on_message
c.connect(get("SECRET_MQTT_HOST"), 1883, 10)
c.subscribe([(f"homeassistant/+/{dev_id}/+/config", 0), (f"doorsensor/{dev_id}/#", 0)])
c.loop_start()
time.sleep(3)
for t in sorted(found):
    c.publish(t, b"", retain=True).wait_for_publish()
    print("cleared", t)
time.sleep(1)
c.loop_stop(); c.disconnect()
print(f"Removed {len(found)} retained topics for {dev_id}")
