"""Door sensor dashboard (wireless, via MQTT).
Shows every door sensor on the broker at http://localhost:8765, refreshing every 2 s.
Edit dashboard_config.json (same folder) with your MQTT broker details, then:
    python door_dashboard.py
"""
import json, threading
from datetime import datetime
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import paho.mqtt.client as mqtt

CFG = json.loads((Path(__file__).parent / "dashboard_config.json").read_text())
HTTP_PORT = int(CFG.get("http_port", 8765))

devices = {}          # id -> {name, door, since, tele, mode, last_seen}
events = []           # newest first
broker = {"connected": False, "error": ""}
lock = threading.Lock()


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def dev(dev_id):
    return devices.setdefault(dev_id, {"id": dev_id, "name": dev_id, "door": "UNKNOWN",
                                       "since": None, "tele": {}, "mode": "", "last_seen": None})


def on_connect(client, userdata, flags, rc, props=None):
    ok = not rc.is_failure if hasattr(rc, "is_failure") else rc == 0
    with lock:
        broker["connected"] = ok
        broker["error"] = "" if ok else f"connect failed: {rc}"
    if ok:
        client.subscribe("doorsensor/#")
        client.subscribe("homeassistant/binary_sensor/+/door/config")


def on_disconnect(client, userdata, flags, rc, props=None):
    with lock:
        broker["connected"] = False


def on_message(client, userdata, msg):
    parts = msg.topic.split("/")
    payload = msg.payload.decode(errors="ignore")
    with lock:
        if parts[0] == "homeassistant":
            if payload:
                try:
                    dev(parts[2])["name"] = json.loads(payload).get("dev", {}).get("name", parts[2])
                except ValueError:
                    pass
            return
        if len(parts) < 3 or not payload:
            return
        d, kind = dev(parts[1]), parts[2]
        if not msg.retain:
            d["last_seen"] = now()
        if kind == "door" and payload in ("OPEN", "CLOSED"):
            if d["door"] != payload:
                d["door"] = payload
                if msg.retain:
                    d["since"] = d["since"] or "before dashboard started"
                else:
                    d["since"] = now()
                    events.insert(0, {"time": now(), "name": d["name"], "door": payload})
                    del events[50:]
        elif kind == "tele":
            try:
                d["tele"] = json.loads(payload)
            except ValueError:
                pass
        elif kind == "mode":
            d["mode"] = payload


def mqtt_thread():
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="door-dashboard")
    if CFG.get("username"):
        c.username_pw_set(CFG["username"], CFG.get("password", ""))
    c.on_connect, c.on_disconnect, c.on_message = on_connect, on_disconnect, on_message
    c.reconnect_delay_set(1, 30)
    while True:
        try:
            c.connect(CFG["host"], int(CFG.get("port", 1883)), keepalive=30)
            c.loop_forever(retry_first_connection=True)
        except Exception as e:
            with lock:
                broker["connected"], broker["error"] = False, str(e)
            threading.Event().wait(3)


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Door Sensors</title>
<style>
 body{font-family:Segoe UI,system-ui,sans-serif;background:#0f172a;color:#e2e8f0;margin:0;padding:32px 16px}
 .w{max-width:880px;margin:auto} h1{font-size:20px;font-weight:600;color:#cbd5e1;margin:0 0 4px}
 .meta{font-size:13px;color:#94a3b8;margin-bottom:24px}
 .dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px;vertical-align:middle}
 .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:16px}
 .card{border-radius:16px;padding:22px;transition:background .3s}
 .OPEN{background:#b91c1c}.CLOSED{background:#15803d}.UNKNOWN{background:#475569}
 .nm{font-size:15px;opacity:.9}.st{font-size:38px;font-weight:700;margin:6px 0 2px;letter-spacing:1px}
 .sm{font-size:13px;opacity:.85;line-height:1.6}
 .bar{height:6px;background:rgba(255,255,255,.25);border-radius:3px;margin-top:8px;overflow:hidden}
 .bar i{display:block;height:100%;background:#fff}
 .tag{display:inline-block;font-size:11px;padding:2px 8px;border-radius:99px;background:rgba(0,0,0,.25);margin-top:8px}
 table{width:100%;margin-top:28px;border-collapse:collapse;font-size:14px}
 th,td{padding:8px 10px;text-align:left;border-bottom:1px solid #1e293b} th{color:#94a3b8;font-weight:500}
 .o{color:#f87171}.c{color:#4ade80} .empty{color:#94a3b8;padding:24px 0}
</style></head><body><div class="w">
<h1>Door Sensors</h1>
<div class="meta"><span class="dot" id="dot"></span><span id="conn">connecting...</span> &middot; refreshes every 2s &middot; <span id="upd"></span></div>
<div class="grid" id="grid"></div>
<table><thead><tr><th>Time</th><th>Door</th><th>Event</th></tr></thead><tbody id="log"></tbody></table>
</div>
<script>
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function refresh(){
  try{
    const s = await (await fetch('/status',{cache:'no-store'})).json();
    document.getElementById('dot').style.background = s.broker.connected ? '#4ade80' : '#f87171';
    document.getElementById('conn').textContent = s.broker.connected ? 'MQTT connected' : ('MQTT not connected ' + (s.broker.error||''));
    document.getElementById('upd').textContent = 'updated ' + new Date().toLocaleTimeString();
    const g = document.getElementById('grid');
    if (!s.devices.length) { g.innerHTML = '<div class="empty">No sensors seen yet. Open or close a door to wake one.</div>'; }
    else g.innerHTML = s.devices.map(d => {
      const t = d.tele || {};
      const batt = t.pct != null ? `Battery ${t.pct}% (${t.v} V)<div class="bar"><i style="width:${t.pct}%"></i></div>` : '';
      return `<div class="card ${esc(d.door)}"><div class="nm">${esc(d.name)}</div>
        <div class="st">${esc(d.door)}</div>
        <div class="sm">${d.since ? 'Since ' + esc(d.since) : ''}<br>
        Last report: ${esc(d.last_seen || 'retained')}${t.rssi != null ? ' &middot; ' + t.rssi + ' dBm' : ''}<br>${batt}</div>
        ${d.mode && d.mode !== 'sleeping' ? `<span class="tag">${esc(d.mode)}</span>` : ''}</div>`;
    }).join('');
    document.getElementById('log').innerHTML = s.events.map(e =>
      `<tr><td>${esc(e.time)}</td><td>${esc(e.name)}</td><td class="${e.door==='OPEN'?'o':'c'}">${esc(e.door)}</td></tr>`).join('');
  }catch(err){
    document.getElementById('conn').textContent = 'Dashboard server not reachable';
    document.getElementById('dot').style.background = '#f87171';
  }
}
refresh(); setInterval(refresh, 2000);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/status"):
            with lock:
                body = json.dumps({"broker": broker, "events": events,
                                   "devices": sorted(devices.values(), key=lambda d: d["name"])}).encode()
            ctype = "application/json"
        else:
            body, ctype = PAGE.encode(), "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    threading.Thread(target=mqtt_thread, daemon=True).start()
    bind = "0.0.0.0" if CFG.get("allow_lan") else "127.0.0.1"
    print(f"Dashboard: http://localhost:{HTTP_PORT}  (broker {CFG['host']}:{CFG.get('port', 1883)})")
    ThreadingHTTPServer((bind, HTTP_PORT), Handler).serve_forever()
