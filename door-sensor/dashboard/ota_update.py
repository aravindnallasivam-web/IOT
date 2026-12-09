"""Update a door sensor over Wi-Fi (no USB).

Usage:
  python ota_update.py door_9968a8 [--bin path\\to\\door_sensor_fw.ino.bin]
                       [--admin-pass doorsensor] [--secrets path\\to\\secrets.h] [--wait 300]

What it does:
  1. Publishes "maintenance" (retained) to doorsensor/<id>/cmd
  2. Asks you to open/close the door once (wakes the sensor) - or press
     "Maintenance mode" in Home Assistant
  3. Waits for the sensor to report mode=maintenance and reads its IP
  4. Uploads the firmware .bin to http://<ip>/update (basic auth admin/<admin-pass>)
  5. Waits for the sensor to reboot and report the new firmware version

The .bin MUST be built from a secrets.h that has the real Wi-Fi + MQTT passwords,
otherwise the sensor goes offline after the update (USB re-flash needed).
"""
import argparse, base64, json, sys, time, uuid, urllib.request
from pathlib import Path
import paho.mqtt.client as mqtt
from secrets_util import read_secrets

HERE = Path(__file__).resolve().parent
DEFAULT_SKETCH_DIRS = [HERE.parent / "firmware" / "door_sensor_fw",
                       Path.home() / "Documents" / "Arduino" / "door_sensor_fw"]


def find_bin():
    found = []
    for d in DEFAULT_SKETCH_DIRS:
        for p in (d / "build").rglob("door_sensor_fw.ino.bin") if (d / "build").exists() else []:
            found.append(p)
    if not found:
        raise SystemExit("No door_sensor_fw.ino.bin found. Build with:\n"
                         '  arduino-cli compile --fqbn "esp32:esp32:esp32c3:CDCOnBoot=cdc" --export-binaries .')
    return max(found, key=lambda p: p.stat().st_mtime)


def upload(ip, bin_path, admin_pass):
    boundary = uuid.uuid4().hex
    data = bin_path.read_bytes()
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"update\"; "
            f"filename=\"{bin_path.name}\"\r\nContent-Type: application/octet-stream\r\n\r\n").encode() \
        + data + f"\r\n--{boundary}--\r\n".encode()
    auth = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
    req = urllib.request.Request(f"http://{ip}/update", data=body, method="POST", headers={
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "Authorization": f"Basic {auth}",
        # ESP32 core 4.x HTTPUpdateServer rejects uploads without a matching Origin (CSRF check)
        "Origin": f"http://{ip}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.status, r.read().decode(errors="ignore")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("device", help="sensor id, e.g. door_9968a8")
    ap.add_argument("--bin")
    ap.add_argument("--admin-pass", default="doorsensor")
    ap.add_argument("--secrets")
    ap.add_argument("--wait", type=int, default=300, help="seconds to wait for the sensor to wake")
    a = ap.parse_args()

    s = read_secrets(a.secrets)
    bin_path = Path(a.bin) if a.bin else find_bin()
    print(f"Firmware file: {bin_path}  ({bin_path.stat().st_size:,} bytes, "
          f"built {time.ctime(bin_path.stat().st_mtime)})")

    base = f"doorsensor/{a.device}"
    state = {"ip": None, "fw": None, "live_mode": None, "live_fw": None}

    def on_msg(c, u, m):
        p = m.payload.decode(errors="ignore")
        if m.topic == base + "/tele" and p:
            t = json.loads(p)
            state["ip"], state["fw"] = t.get("ip"), t.get("fw")
            if not m.retain:
                state["live_fw"] = t.get("fw")
        elif m.topic == base + "/mode" and not m.retain:
            state["live_mode"] = p

    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="door-ota")
    c.username_pw_set(s["SECRET_MQTT_USER"], s["SECRET_MQTT_PASS"])
    c.on_message = on_msg
    c.connect(s["SECRET_MQTT_HOST"], s["SECRET_MQTT_PORT"], 10)
    c.subscribe([(base + "/tele", 0), (base + "/mode", 0)])
    c.loop_start()
    time.sleep(2)
    if not state["fw"]:
        c.loop_stop()
        raise SystemExit(f"No data for {a.device} on the broker. Check the sensor id (python mqtt_peek.py).")
    print(f"Current firmware on {a.device}: {state['fw']} (last IP {state['ip']})")

    c.publish(base + "/cmd", "maintenance", retain=True).wait_for_publish()
    print("\n>>> Now OPEN and CLOSE the door once to wake the sensor "
          "(or press 'Maintenance mode' in Home Assistant).\n")
    t0 = time.time()
    while state["live_mode"] != "maintenance" and time.time() - t0 < a.wait:
        time.sleep(0.5)
    if state["live_mode"] != "maintenance":
        c.publish(base + "/cmd", b"", retain=True).wait_for_publish()   # don't leave it pending
        c.loop_stop()
        raise SystemExit("Sensor did not enter maintenance mode in time. Nothing was changed.")
    time.sleep(1)
    print(f"Sensor is in maintenance mode at {state['ip']}. Uploading...")

    status, text = upload(state["ip"], bin_path, a.admin_pass)
    print(f"Upload response {status}: {text.strip()[:120]}")
    if "success" not in text.lower():
        c.loop_stop()
        raise SystemExit("Upload did not report success. Sensor keeps its old firmware.")

    print("Waiting for the sensor to reboot and report in (if it stays silent while on USB, press RESET)...")
    state["live_fw"] = None
    t0 = time.time()
    while not state["live_fw"] and time.time() - t0 < 120:
        time.sleep(0.5)
    c.loop_stop()
    if state["live_fw"]:
        print(f"DONE. {a.device} is now running firmware {state['live_fw']}.")
    else:
        print("Uploaded, but the sensor has not reported back within 2 minutes.\n"
              "If it never does, the build probably had wrong Wi-Fi/MQTT settings: re-flash over USB.")


if __name__ == "__main__":
    sys.exit(main())
