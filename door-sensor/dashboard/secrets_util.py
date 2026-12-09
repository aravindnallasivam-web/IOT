"""Shared helper: locate and read the firmware's secrets.h (values are never printed).

Search order:
  1. --secrets <path> argument (handled by callers) or DOOR_SECRETS environment variable
  2. <repo>/door-sensor/firmware/door_sensor_fw/secrets.h
  3. ~/Documents/Arduino/door_sensor_fw/secrets.h   (the working copy on the main PC)
"""
import os, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CANDIDATES = [
    HERE.parent / "firmware" / "door_sensor_fw" / "secrets.h",
    Path.home() / "Documents" / "Arduino" / "door_sensor_fw" / "secrets.h",
]


def find_secrets(explicit=None):
    paths = [Path(explicit)] if explicit else []
    if os.environ.get("DOOR_SECRETS"):
        paths.append(Path(os.environ["DOOR_SECRETS"]))
    paths += CANDIDATES
    for p in paths:
        if p.is_file():
            return p
    raise SystemExit("secrets.h not found. Copy secrets.example.h to secrets.h and fill it in, "
                     "or pass --secrets <path>.")


def read_secrets(explicit=None):
    path = find_secrets(explicit)
    text = path.read_text(encoding="utf-8", errors="ignore")
    out = {"_path": str(path)}
    for k in ("SECRET_WIFI_SSID", "SECRET_WIFI_PASS", "SECRET_MQTT_HOST", "SECRET_MQTT_USER",
              "SECRET_MQTT_PASS", "SECRET_DEVICE_NAME"):
        m = re.search(r'#define\s+' + k + r'\s+"([^"]*)"', text)
        out[k] = m.group(1) if m else ""
    m = re.search(r'#define\s+SECRET_MQTT_PORT\s+(\d+)', text)
    out["SECRET_MQTT_PORT"] = int(m.group(1)) if m else 1883
    return out


if __name__ == "__main__":
    s = read_secrets()
    print("secrets.h:", s["_path"])
    for k, v in s.items():
        if k.startswith("_"):
            continue
        print(f"  {k}: " + (f"length {len(v)}" if "PASS" in k else str(v)))
    if not s["SECRET_WIFI_PASS"] or not s["SECRET_MQTT_PASS"]:
        print("WARNING: a password is empty - a build from this file will NOT connect.")
