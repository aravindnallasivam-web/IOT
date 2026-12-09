"""Test the MQTT login using secrets.h (passwords never printed) and write dashboard_config.json.
Usage: python mqtt_check.py [--secrets path]"""
import json, sys, time
from pathlib import Path
import paho.mqtt.client as mqtt
from secrets_util import read_secrets

s = read_secrets(sys.argv[sys.argv.index("--secrets") + 1] if "--secrets" in sys.argv else None)
host, user, pw, port = s["SECRET_MQTT_HOST"], s["SECRET_MQTT_USER"], s["SECRET_MQTT_PASS"], s["SECRET_MQTT_PORT"]

result = {}
def on_connect(c, u, f, rc, p=None):
    result["rc"] = str(rc)
c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="door-check")
c.username_pw_set(user, pw)
c.on_connect = on_connect
c.connect(host, port, 10)
c.loop_start()
for _ in range(50):
    if "rc" in result:
        break
    time.sleep(0.1)
c.loop_stop(); c.disconnect()
print(f"MQTT login to {host}:{port} as {user}: {result.get('rc', 'timeout')}")

here = Path(__file__).resolve().parent
cfgp = here / "dashboard_config.json"
cfg = json.loads(cfgp.read_text()) if cfgp.exists() else \
    json.loads((here / "dashboard_config.example.json").read_text())
cfg.update(host=host, port=port, username=user, password=pw)
cfgp.write_text(json.dumps(cfg, indent=2))
print("dashboard_config.json updated")
