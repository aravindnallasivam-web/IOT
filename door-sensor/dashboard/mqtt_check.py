"""Test MQTT login using the values in secrets.h (password is never printed),
and copy them into dashboard_config.json."""
import json, re, time
from pathlib import Path
import paho.mqtt.client as mqtt

here = Path(__file__).resolve().parent
s = (here.parent / "firmware/door_sensor_fw/secrets.h").read_text()
get = lambda k: re.search(rf'#define\s+{k}\s+"([^"]*)"', s).group(1)
host, user, pw = get("SECRET_MQTT_HOST"), get("SECRET_MQTT_USER"), get("SECRET_MQTT_PASS")

result = {}
def on_connect(c, u, f, rc, p=None):
    result["rc"] = str(rc)
c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="door-check")
c.username_pw_set(user, pw)
c.on_connect = on_connect
c.connect(host, 1883, 10)
c.loop_start()
for _ in range(50):
    if "rc" in result: break
    time.sleep(0.1)
c.loop_stop(); c.disconnect()
print(f"MQTT login to {host} as {user}: {result.get('rc', 'timeout')}")

cfgp = here / "dashboard_config.json"
cfg = json.loads(cfgp.read_text())
cfg.update(host=host, username=user, password=pw)
cfgp.write_text(json.dumps(cfg, indent=2))
print("dashboard_config.json updated")
