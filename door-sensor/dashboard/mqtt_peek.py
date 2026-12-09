"""Show retained + live door-sensor MQTT messages for N seconds.
Usage: python mqtt_peek.py [seconds] [--secrets path]"""
import sys, time
import paho.mqtt.client as mqtt
from secrets_util import read_secrets

args = [a for a in sys.argv[1:]]
sec_path = args[args.index("--secrets") + 1] if "--secrets" in args else None
secs = float(args[0]) if args and not args[0].startswith("-") else 5
s = read_secrets(sec_path)


def on_msg(c, u, m):
    p = m.payload.decode(errors="ignore")
    if m.topic.startswith("homeassistant/") and len(p) > 400:
        p = p[:400] + "..."
    print(f"{time.strftime('%H:%M:%S')} {'R' if m.retain else 'L'} {m.topic} = {p}", flush=True)


c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="door-peek")
c.username_pw_set(s["SECRET_MQTT_USER"], s["SECRET_MQTT_PASS"])
c.on_message = on_msg
c.connect(s["SECRET_MQTT_HOST"], s["SECRET_MQTT_PORT"], 10)
c.subscribe([("doorsensor/#", 0), ("homeassistant/binary_sensor/#", 0)])
c.loop_start(); time.sleep(secs); c.loop_stop()
