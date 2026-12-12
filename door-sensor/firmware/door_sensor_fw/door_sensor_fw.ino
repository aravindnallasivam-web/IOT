/*
  Door Sensor Firmware  -  ESP32-C3 Super Mini + MC-38 reed switch
  -----------------------------------------------------------------
  - Deep sleep; wakes on door open AND close (GPIO3) + 6 h heartbeat
  - Optional SECOND reed switch on GPIO4 (two doors/windows, one board)
  - Publishes to MQTT with Home Assistant auto-discovery (retained state,
    so HA shows the real door state while the board sleeps)
  - Wi-Fi / MQTT setup portal (AP "DoorSensor-xxxxxx") - no secrets in code
  - Battery voltage + % (100k/100k or 1M/1M divider, optional):
    on GPIO4 for a one-door build, on GPIO0 when GPIO4 is the second door
  - Maintenance mode from HA: stays awake 10 min with web OTA update page
  - Fast reconnect (cached channel/BSSID, optional static IP), debounce,
    retry back-off, and a final re-check so no event is lost before sleep

  Wiring (one door):   MC-38 -> GPIO3 + GND | battery divider mid-point -> GPIO4
  Wiring (two doors):  MC-38 #1 -> GPIO3 + GND | MC-38 #2 -> GPIO4 + GND
                       battery divider mid-point -> GPIO0
  Board:   esp32:esp32:esp32c3  (USB CDC On Boot = Enabled)
*/
#include <WiFi.h>
#include <WebServer.h>
#include <DNSServer.h>
#include <HTTPUpdateServer.h>
#include <Preferences.h>
#include <PubSubClient.h>
#include <ESPmDNS.h>
#include "secrets.h"
#include <esp_sleep.h>
#include <esp_mac.h>
#include <driver/gpio.h>

#define FW_VERSION "1.1.0"

// ---------------- Pins ----------------
#define DOOR_PIN  3     // reed switch 1 to GND (LOW = closed)
#define DOOR2_PIN 4     // reed switch 2 to GND (only when "two doors" is on)
#define LED_PIN   8     // onboard LED, active LOW
#define BTN_PIN   9     // BOOT button, active LOW
#define BATT_PIN  4     // battery divider mid-point (ADC1), one-door build
#define BATT_PIN_TWO 0  // battery divider mid-point when GPIO4 is door 2

// ---------------- Optional build defaults (set them in secrets.h) ----------------
#ifndef SECRET_TWO_DOORS
#define SECRET_TWO_DOORS 0          // 1 = second reed switch on GPIO4
#endif
#ifndef SECRET_BATT_FITTED
#define SECRET_BATT_FITTED 0        // 1 = battery divider is soldered
#endif
#ifndef SECRET_DOOR1_NAME
#define SECRET_DOOR1_NAME "Door 1"
#endif
#ifndef SECRET_DOOR2_NAME
#define SECRET_DOOR2_NAME "Door 2"
#endif

// ---------------- Timing ----------------
static const uint32_t HEARTBEAT_S       = 6UL * 3600UL;
// HA marks entities "unavailable" if nothing arrives for this long (dead battery / broken sensor)
static const uint32_t EXPIRE_S          = HEARTBEAT_S + 3600UL;
static const uint32_t WIFI_TIMEOUT_MS   = 8000;
static const uint32_t MQTT_TIMEOUT_MS   = 4000;
static const uint32_t PORTAL_TIMEOUT_MS = 5UL * 60UL * 1000UL;
static const uint32_t MAINT_TIMEOUT_MS  = 10UL * 60UL * 1000UL;
static const uint32_t DEBOUNCE_MS       = 80;
static const float    LOW_BATT_V        = 3.45f;
static const char*    AP_PASSWORD       = "doorsensor";
static const uint32_t RTC_MAGIC         = 0xD00A5E01;

// ---------------- State kept across deep sleep ----------------
RTC_DATA_ATTR uint32_t rtcMagic = 0;
RTC_DATA_ATTR int32_t  rtcChannel = 0;
RTC_DATA_ATTR uint8_t  rtcBssid[6];
RTC_DATA_ATTR uint8_t  rtcFailCount = 0;
RTC_DATA_ATTR int8_t   rtcLastSent[2] = {-1, -1};   // per door: -1 unknown, 0 closed, 1 open
RTC_DATA_ATTR uint32_t rtcWakeCount = 0;
RTC_DATA_ATTR uint32_t rtcBrokerIp = 0;     // cached mDNS result

// ---------------- Config (NVS) ----------------
struct Config {
  String ssid, pass, mqttHost, mqttUser, mqttPass, name, ip, gw, mask, dns, adminPass;
  String door1Name, door2Name;        // entity names, used only with two doors
  uint16_t mqttPort = 1883;
  bool battEnabled = false;
  bool twoDoors = false;
  float battCal = 1.0f;               // multimeter correction for the battery reading
  bool valid() const { return ssid.length() && mqttHost.length(); }
} cfg;

static const uint8_t DOOR_PINS[2] = {DOOR_PIN, DOOR2_PIN};
int doorCount() { return cfg.twoDoors ? 2 : 1; }
int battPin()   { return cfg.twoDoors ? BATT_PIN_TWO : BATT_PIN; }

Preferences prefs;
WiFiClient net;
PubSubClient mqtt(net);
WebServer server(80);
DNSServer dns;
HTTPUpdateServer updater;

String devId, base;                  // "door_a1b2c3", "doorsensor/door_a1b2c3"
volatile bool cmdMaintenance = false, cmdSetup = false;
const char* wakeReason = "power_on";

void goSleep(uint32_t seconds);
void runPortal();

// ======================= Helpers =======================
#define LOG(...) do { Serial.printf(__VA_ARGS__); Serial.println(); } while (0)

void led(bool on) { digitalWrite(LED_PIN, on ? LOW : HIGH); }

void loadConfig() {
  prefs.begin("doorcfg", true);
  cfg.ssid      = prefs.getString("ssid", SECRET_WIFI_SSID);
  cfg.pass      = prefs.getString("pass", SECRET_WIFI_PASS);
  cfg.mqttHost  = prefs.getString("mhost", SECRET_MQTT_HOST);
  cfg.mqttPort  = prefs.getUShort("mport", SECRET_MQTT_PORT);
  cfg.mqttUser  = prefs.getString("muser", SECRET_MQTT_USER);
  cfg.mqttPass  = prefs.getString("mpass", SECRET_MQTT_PASS);
  cfg.name      = prefs.getString("name", SECRET_DEVICE_NAME);
  cfg.ip        = prefs.getString("ip", "");
  cfg.gw        = prefs.getString("gw", "");
  cfg.mask      = prefs.getString("mask", "255.255.255.0");
  cfg.dns       = prefs.getString("dns", "");
  cfg.adminPass = prefs.getString("apass", "doorsensor");
  cfg.battEnabled = prefs.getBool("batt", SECRET_BATT_FITTED);
  cfg.twoDoors  = prefs.getBool("two", SECRET_TWO_DOORS);
  cfg.door1Name = prefs.getString("d1name", SECRET_DOOR1_NAME);
  cfg.door2Name = prefs.getString("d2name", SECRET_DOOR2_NAME);
  cfg.battCal   = prefs.getFloat("bcal", 1.0f);
  bool firstBoot = !prefs.isKey("two");
  prefs.end();
  // The wiring of a board never changes, so remember it on the first boot.
  // A later Wi-Fi update built for another sensor then cannot switch it over.
  if (firstBoot) {
    prefs.begin("doorcfg", false);
    prefs.putBool("two", cfg.twoDoors);
    prefs.putBool("batt", cfg.battEnabled);
    prefs.end();
  }
}

void saveConfig() {
  prefs.begin("doorcfg", false);
  prefs.putString("ssid", cfg.ssid);   prefs.putString("pass", cfg.pass);
  prefs.putString("mhost", cfg.mqttHost); prefs.putUShort("mport", cfg.mqttPort);
  prefs.putString("muser", cfg.mqttUser); prefs.putString("mpass", cfg.mqttPass);
  prefs.putString("name", cfg.name);   prefs.putString("ip", cfg.ip);
  prefs.putString("gw", cfg.gw);       prefs.putString("mask", cfg.mask);
  prefs.putString("dns", cfg.dns);     prefs.putString("apass", cfg.adminPass);
  prefs.putBool("batt", cfg.battEnabled);
  prefs.putBool("two", cfg.twoDoors);
  prefs.putString("d1name", cfg.door1Name); prefs.putString("d2name", cfg.door2Name);
  prefs.putFloat("bcal", cfg.battCal);
  prefs.end();
}

// Quick reading of door i (0 or 1), no debounce.
int rawDoor(int i) { return digitalRead(DOOR_PINS[i]) == HIGH ? 1 : 0; }

// Returns 1 = OPEN, 0 = CLOSED for door i. Waits until the reading is stable.
int readDoor(int i) {
  const int DOOR_PIN_I = DOOR_PINS[i];
  int s = digitalRead(DOOR_PIN_I);
  uint32_t stableSince = millis(), start = millis();
  while (millis() - stableSince < DEBOUNCE_MS && millis() - start < 1000) {
    delay(5);
    int n = digitalRead(DOOR_PIN_I);
    if (n != s) { s = n; stableSince = millis(); }
  }
  return s == HIGH ? 1 : 0;
}

float readBatteryV() {
  if (!cfg.battEnabled) return NAN;
  uint32_t mv = 0;
  for (int i = 0; i < 16; i++) mv += analogReadMilliVolts(battPin());
  return (mv / 16.0f) * 2.0f * cfg.battCal / 1000.0f;      // 1:2 divider
}

int batteryPct(float v) {
  static const float tbl[][2] = {{4.20,100},{4.10,90},{4.00,79},{3.90,66},{3.80,51},
                                 {3.70,35},{3.60,18},{3.50,8},{3.40,3},{3.30,0}};
  if (isnan(v)) return -1;
  if (v >= tbl[0][0]) return 100;
  for (int i = 1; i < 10; i++)
    if (v >= tbl[i][0])
      return (int)(tbl[i][1] + (v - tbl[i][0]) * (tbl[i-1][1] - tbl[i][1]) / (tbl[i-1][0] - tbl[i][0]));
  return 0;
}

bool waitWiFi(uint32_t timeout) {
  uint32_t t = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t < timeout) delay(20);
  return WiFi.status() == WL_CONNECTED;
}

bool connectWiFi() {
  uint32_t t0 = millis();
  WiFi.persistent(false);
  WiFi.setHostname(("door-" + devId.substring(5)).c_str());
  WiFi.mode(WIFI_STA);
  WiFi.setTxPower(WIFI_POWER_8_5dBm);          // Super Mini antenna fix
  if (cfg.ip.length()) {
    IPAddress ip, gw, mask, d;
    if (ip.fromString(cfg.ip) && gw.fromString(cfg.gw) && mask.fromString(cfg.mask)) {
      if (!d.fromString(cfg.dns)) d = gw;
      WiFi.config(ip, gw, mask, d);
    }
  }
  bool ok = false;
  if (rtcMagic == RTC_MAGIC && rtcChannel > 0) {             // fast path
    WiFi.begin(cfg.ssid.c_str(), cfg.pass.c_str(), rtcChannel, rtcBssid, true);
    ok = waitWiFi(WIFI_TIMEOUT_MS / 2);
    if (!ok) { rtcMagic = 0; WiFi.disconnect(); delay(50); }
  }
  if (!ok) {
    WiFi.begin(cfg.ssid.c_str(), cfg.pass.c_str());
    ok = waitWiFi(WIFI_TIMEOUT_MS);
  }
  if (ok) {
    rtcChannel = WiFi.channel();
    memcpy(rtcBssid, WiFi.BSSID(), 6);
    rtcMagic = RTC_MAGIC;
    LOG("WiFi ok in %lu ms, IP %s, RSSI %d", millis() - t0, WiFi.localIP().toString().c_str(), WiFi.RSSI());
  } else {
    LOG("WiFi failed (status %d)", WiFi.status());
  }
  return ok;
}

void onMqtt(char* topic, byte* payload, unsigned int len) {
  if (len == 0) return;                                       // our own "clear"
  String p; for (unsigned i = 0; i < len; i++) p += (char)payload[i];
  LOG("CMD %s", p.c_str());
  if (p == "maintenance") cmdMaintenance = true;
  else if (p == "setup")  cmdSetup = true;
}

bool connectMqtt() {
  if (cfg.mqttHost.endsWith(".local")) {                     // auto-find Home Assistant
    if (!rtcBrokerIp) {
      MDNS.begin(("door-" + devId.substring(5)).c_str());
      IPAddress ip = MDNS.queryHost(cfg.mqttHost.substring(0, cfg.mqttHost.length() - 6), 2500);
      MDNS.end();
      if (ip == IPAddress((uint32_t)0)) { LOG("Could not find %s on the network", cfg.mqttHost.c_str()); return false; }
      rtcBrokerIp = (uint32_t)ip;
      LOG("Found %s at %s", cfg.mqttHost.c_str(), ip.toString().c_str());
    }
    mqtt.setServer(IPAddress(rtcBrokerIp), cfg.mqttPort);
  } else {
    mqtt.setServer(cfg.mqttHost.c_str(), cfg.mqttPort);
  }
  mqtt.setBufferSize(1024);
  mqtt.setSocketTimeout(3);
  mqtt.setCallback(onMqtt);
  uint32_t t = millis();
  while (!mqtt.connected() && millis() - t < MQTT_TIMEOUT_MS) {
    bool ok = cfg.mqttUser.length()
      ? mqtt.connect(devId.c_str(), cfg.mqttUser.c_str(), cfg.mqttPass.c_str())
      : mqtt.connect(devId.c_str());
    if (!ok) { LOG("MQTT connect failed rc=%d", mqtt.state()); delay(300); }
  }
  if (!mqtt.connected()) rtcBrokerIp = 0;
  return mqtt.connected();
}

void pub(const String& topic, const String& payload, bool retain = true) {
  mqtt.publish(topic.c_str(), payload.c_str(), retain);
}

// ======================= Home Assistant =======================
void discovery(const char* comp, const char* key, String body) {
  String topic = String("homeassistant/") + comp + "/" + devId + "/" + key + "/config";
  if (!body.length()) { pub(topic, ""); return; }             // remove entity
  String dev = "\"dev\":{\"ids\":[\"" + devId + "\"],\"name\":\"" + cfg.name +
               "\",\"mf\":\"DIY\",\"mdl\":\"ESP32-C3 Door Sensor\",\"sw\":\"" FW_VERSION "\"}";
  // Sensors (not buttons) expire, so a dead sensor shows "unavailable" instead of a stale state
  String exp = strcmp(comp, "button") ? ",\"exp_aft\":" + String(EXPIRE_S) : String("");
  pub(topic, "{" + body + exp + ",\"uniq_id\":\"" + devId + "_" + key + "\"," + dev + "}");
}

void publishDiscovery() {
  String t = base + "/tele";
  if (cfg.twoDoors) {
    discovery("binary_sensor", "door",
      "\"name\":\"" + cfg.door1Name + "\",\"dev_cla\":\"door\",\"stat_t\":\"" + base + "/door\",\"pl_on\":\"OPEN\",\"pl_off\":\"CLOSED\"");
    discovery("binary_sensor", "door2",
      "\"name\":\"" + cfg.door2Name + "\",\"dev_cla\":\"door\",\"stat_t\":\"" + base + "/door2\",\"pl_on\":\"OPEN\",\"pl_off\":\"CLOSED\"");
  } else {
    discovery("binary_sensor", "door",
      "\"name\":null,\"dev_cla\":\"door\",\"stat_t\":\"" + base + "/door\",\"pl_on\":\"OPEN\",\"pl_off\":\"CLOSED\"");
    discovery("binary_sensor", "door2", "");
  }
  if (cfg.battEnabled) {
    discovery("sensor", "battery",
      "\"name\":\"Battery\",\"dev_cla\":\"battery\",\"unit_of_meas\":\"%\",\"stat_cla\":\"measurement\",\"stat_t\":\"" + t + "\",\"val_tpl\":\"{{ value_json.pct }}\"");
    discovery("sensor", "voltage",
      "\"name\":\"Battery voltage\",\"dev_cla\":\"voltage\",\"unit_of_meas\":\"V\",\"stat_cla\":\"measurement\",\"ent_cat\":\"diagnostic\",\"stat_t\":\"" + t + "\",\"val_tpl\":\"{{ value_json.v }}\"");
    discovery("binary_sensor", "batt_low",
      "\"name\":\"Battery low\",\"dev_cla\":\"battery\",\"ent_cat\":\"diagnostic\",\"stat_t\":\"" + t + "\",\"val_tpl\":\"{{ 'ON' if value_json.v < " + String(LOW_BATT_V, 2) + " else 'OFF' }}\"");
  } else {
    discovery("sensor", "battery", ""); discovery("sensor", "voltage", ""); discovery("binary_sensor", "batt_low", "");
  }
  discovery("sensor", "rssi",
    "\"name\":\"Wi-Fi signal\",\"dev_cla\":\"signal_strength\",\"unit_of_meas\":\"dBm\",\"ent_cat\":\"diagnostic\",\"stat_t\":\"" + t + "\",\"val_tpl\":\"{{ value_json.rssi }}\"");
  discovery("sensor", "wakes",
    "\"name\":\"Wake count\",\"ic\":\"mdi:counter\",\"stat_cla\":\"total_increasing\",\"ent_cat\":\"diagnostic\",\"stat_t\":\"" + t + "\",\"val_tpl\":\"{{ value_json.wakes }}\"");
  discovery("sensor", "wake_reason",
    "\"name\":\"Last wake reason\",\"ic\":\"mdi:sleep-off\",\"ent_cat\":\"diagnostic\",\"stat_t\":\"" + t + "\",\"val_tpl\":\"{{ value_json.reason }}\"");
  discovery("sensor", "mode",
    "\"name\":\"Mode\",\"ic\":\"mdi:information-outline\",\"ent_cat\":\"diagnostic\",\"stat_t\":\"" + base + "/mode\"");
  discovery("button", "maintenance",
    "\"name\":\"Maintenance mode\",\"ic\":\"mdi:wrench\",\"ent_cat\":\"config\",\"cmd_t\":\"" + base + "/cmd\",\"pl_prs\":\"maintenance\",\"ret\":true");
  discovery("button", "setup",
    "\"name\":\"Setup portal\",\"ic\":\"mdi:wifi-cog\",\"ent_cat\":\"config\",\"cmd_t\":\"" + base + "/cmd\",\"pl_prs\":\"setup\",\"ret\":true");
}

void publishDoor(int i, int open) {
  pub(base + (i ? "/door2" : "/door"), open ? "OPEN" : "CLOSED");
  rtcLastSent[i] = open;
  LOG("Published door %d %s", i + 1, open ? "OPEN" : "CLOSED");
}

void publishTele() {
  float v = readBatteryV();
  String j = "{\"rssi\":" + String(WiFi.RSSI()) + ",\"wakes\":" + String(rtcWakeCount) +
             ",\"reason\":\"" + wakeReason + "\",\"fw\":\"" FW_VERSION "\",\"ip\":\"" + WiFi.localIP().toString() + "\"";
  if (!isnan(v)) j += ",\"v\":" + String(v, 2) + ",\"pct\":" + String(batteryPct(v));
  j += "}";
  pub(base + "/tele", j);
}

// Pump MQTT so retained commands arrive, and outgoing data is flushed.
void mqttPump(uint32_t ms) {
  uint32_t t = millis();
  while (millis() - t < ms) { mqtt.loop(); delay(10); }
}

void clearCmd() { mqtt.publish((base + "/cmd").c_str(), (const uint8_t*)"", 0, true); }

void disconnectAll() {
  if (mqtt.connected()) { mqttPump(100); mqtt.disconnect(); }
  delay(20);
  WiFi.disconnect(true);
  WiFi.mode(WIFI_OFF);
}

// ======================= Sleep =======================
void goSleep(uint32_t seconds) {
  bool pending = false;
  for (int i = 0; i < doorCount(); i++) {
    gpio_num_t pin = (gpio_num_t)DOOR_PINS[i];
    int now = digitalRead(pin) == HIGH ? 1 : 0;
    // State differs from what HA knows -> wake again almost immediately to send it.
    if (rtcLastSent[i] != -1 && now != rtcLastSent[i]) pending = true;
    // Keep the pull-up alive during deep sleep (otherwise the pin floats and never wakes)
    gpio_hold_dis(pin);
    gpio_pullup_en(pin);
    gpio_pulldown_dis(pin);
    gpio_sleep_set_pull_mode(pin, GPIO_PULLUP_ONLY);
    gpio_hold_en(pin);
    // Each door wakes the board on its own next change (open -> close, closed -> open)
#if ESP_IDF_VERSION_MAJOR >= 6
    esp_sleep_enable_gpio_wakeup_on_hp_periph_powerdown(1ULL << pin,
        now ? ESP_GPIO_WAKEUP_GPIO_LOW : ESP_GPIO_WAKEUP_GPIO_HIGH);
#else
    esp_deep_sleep_enable_gpio_wakeup(1ULL << pin,
        now ? ESP_GPIO_WAKEUP_GPIO_LOW : ESP_GPIO_WAKEUP_GPIO_HIGH);
#endif
    LOG("Door %d will wake on %s", i + 1, now ? "CLOSE" : "OPEN");
  }
  if (rtcFailCount == 0 && pending && seconds > 2) seconds = 1;
  gpio_deep_sleep_hold_en();
  esp_sleep_enable_timer_wakeup((uint64_t)seconds * 1000000ULL);
  led(false);
  LOG("Sleeping %lu s", seconds);
  Serial.flush();
  delay(10);
  esp_deep_sleep_start();
}

uint32_t backoffSeconds(uint8_t fails) {
  if (fails <= 1) return 60;
  if (fails == 2) return 300;
  return 1800;
}

// ======================= Web pages =======================
String esc(const String& s) {
  String o; o.reserve(s.length() + 8);
  for (char c : s) {
    if (c == '&') o += "&amp;"; else if (c == '<') o += "&lt;"; else if (c == '>') o += "&gt;";
    else if (c == '"') o += "&quot;"; else o += c;
  }
  return o;
}

const char CSS[] PROGMEM = "<meta name=viewport content='width=device-width,initial-scale=1'><style>"
  "body{font-family:system-ui,sans-serif;background:#0f172a;color:#e2e8f0;margin:0;padding:20px}"
  ".w{max-width:420px;margin:auto}h1{font-size:20px}h2{font-size:14px;color:#94a3b8;margin:22px 0 6px;text-transform:uppercase}"
  "label{display:block;font-size:13px;margin:10px 0 4px;color:#cbd5e1}"
  "input{width:100%;box-sizing:border-box;padding:10px;border-radius:8px;border:1px solid #334155;background:#1e293b;color:#e2e8f0}"
  "button,.b{display:block;width:100%;margin-top:22px;padding:12px;border:0;border-radius:8px;background:#2563eb;color:#fff;font-size:16px;text-align:center;text-decoration:none}"
  ".r{display:flex;gap:8px;align-items:center}.r input{width:auto}small{color:#94a3b8}</style>";

String field(const char* label, const char* name, const String& val, const char* type = "text", const char* extra = "") {
  return String("<label>") + label + "</label><input type=" + type + " name=" + name +
         " value=\"" + esc(val) + "\" " + extra + ">";
}

void handlePortalRoot() {
  String opts;
  int n = WiFi.scanComplete();
  for (int i = 0; i < n && i < 20; i++) opts += "<option value=\"" + esc(WiFi.SSID(i)) + "\">";
  String h = "<!DOCTYPE html><html><head><title>Door Sensor Setup</title>" + String(CSS) + "</head><body><div class=w>";
  h += "<h1>Door Sensor Setup</h1><small>ID " + devId + " &middot; firmware " FW_VERSION "</small>";
  h += "<form method=post action=/save><h2>Wi-Fi</h2>";
  h += field("Network name (SSID)", "ssid", cfg.ssid, "text", "list=nets required");
  h += "<datalist id=nets>" + opts + "</datalist>";
  h += field("Password", "pass", "", "password", "placeholder='leave blank to keep current'");
  h += "<h2>MQTT broker</h2>";
  h += field("Host / IP (Home Assistant)", "mhost", cfg.mqttHost, "text", "required");
  h += field("Port", "mport", String(cfg.mqttPort), "number");
  h += field("Username", "muser", cfg.mqttUser);
  h += field("Password", "mpass", "", "password", "placeholder='leave blank to keep current'");
  h += "<h2>Device</h2>";
  h += field("Name in Home Assistant", "name", cfg.name);
  h += "<div class=r><input type=checkbox name=batt value=1" + String(cfg.battEnabled ? " checked" : "") +
       "><span>Battery divider fitted (GPIO4, or GPIO0 with two doors)</span></div>";
  h += field("Battery correction (1.000 = none)", "bcal", String(cfg.battCal, 3));
  h += "<div class=r><input type=checkbox name=two value=1" + String(cfg.twoDoors ? " checked" : "") +
       "><span>Second door switch fitted on GPIO4</span></div>";
  h += field("Door 1 name (used with two doors)", "d1name", cfg.door1Name);
  h += field("Door 2 name", "d2name", cfg.door2Name);
  h += field("Admin password (for firmware updates)", "apass", "", "password", "placeholder='leave blank to keep current'");
  h += "<h2>Static IP (optional, faster wake)</h2>";
  h += field("IP address", "ip", cfg.ip, "text", "placeholder='blank = DHCP'");
  h += field("Gateway", "gw", cfg.gw);
  h += field("Subnet mask", "mask", cfg.mask);
  h += field("DNS", "dns", cfg.dns);
  h += "<button type=submit>Save &amp; restart</button></form></div></body></html>";
  server.send(200, "text/html", h);
}

void handlePortalSave() {
  auto a = [](const char* k) { return server.arg(k); };
  cfg.ssid = a("ssid");
  if (a("pass").length())  cfg.pass = a("pass");
  cfg.mqttHost = a("mhost");
  cfg.mqttPort = a("mport").toInt() > 0 ? a("mport").toInt() : 1883;
  cfg.mqttUser = a("muser");
  if (a("mpass").length()) cfg.mqttPass = a("mpass");
  if (a("name").length())  cfg.name = a("name");
  if (a("apass").length()) cfg.adminPass = a("apass");
  cfg.battEnabled = server.hasArg("batt");
  cfg.twoDoors = server.hasArg("two");
  if (a("d1name").length()) cfg.door1Name = a("d1name");
  if (a("d2name").length()) cfg.door2Name = a("d2name");
  { float f = a("bcal").toFloat(); if (f > 0.5f && f < 1.5f) cfg.battCal = f; }
  cfg.ip = a("ip"); cfg.gw = a("gw"); cfg.mask = a("mask"); cfg.dns = a("dns");
  saveConfig();
  rtcMagic = 0; rtcFailCount = 0; rtcBrokerIp = 0;
  server.send(200, "text/html", "<!DOCTYPE html><html><head>" + String(CSS) +
    "</head><body><div class=w><h1>Saved</h1><p>The sensor is restarting and will connect to <b>" +
    esc(cfg.ssid) + "</b>. You can close this page.</p></div></body></html>");
  LOG("Config saved, restarting");
  delay(1500);
  ESP.restart();
}

void runPortal() {
  disconnectAll();
  String ap = "DoorSensor-" + devId.substring(5);
  WiFi.mode(WIFI_AP_STA);
  WiFi.setTxPower(WIFI_POWER_8_5dBm);          // Super Mini antenna fix
  WiFi.softAP(ap.c_str(), AP_PASSWORD);
  delay(200);
  WiFi.scanNetworks(true);                                    // async scan for the list
  dns.start(53, "*", WiFi.softAPIP());
  server.on("/", handlePortalRoot);
  server.on("/save", HTTP_POST, handlePortalSave);
  server.onNotFound([]() { server.sendHeader("Location", "http://" + WiFi.softAPIP().toString() + "/"); server.send(302); });
  server.begin();
  LOG("SETUP PORTAL: join Wi-Fi '%s' (password '%s') and open http://%s",
      ap.c_str(), AP_PASSWORD, WiFi.softAPIP().toString().c_str());
  int lastSta = 0;
  uint32_t t = millis();
  while (millis() - t < PORTAL_TIMEOUT_MS || WiFi.softAPgetStationNum() > 0) {
    dns.processNextRequest();
    int sta = WiFi.softAPgetStationNum();
    if (sta != lastSta) { LOG("Portal clients: %d", sta); lastSta = sta; }
    server.handleClient();
    led((millis() / 500) % 2);                                // slow blink
    if (WiFi.scanComplete() == WIFI_SCAN_FAILED) WiFi.scanNetworks(true);
    if (millis() - t > 3 * PORTAL_TIMEOUT_MS) break;          // hard cap
    delay(5);
  }
  LOG("Portal timed out");
  server.stop(); dns.stop();
  WiFi.softAPdisconnect(true);
  goSleep(cfg.valid() ? backoffSeconds(rtcFailCount) : 3600);
}

// ======================= Maintenance (OTA) =======================
void runMaintenance() {
  pub(base + "/mode", "maintenance");
  updater.setup(&server, "/update", "admin", cfg.adminPass);
  server.on("/", []() {
    float v = readBatteryV();
    String h = "<!DOCTYPE html><html><head><title>Door Sensor</title>" + String(CSS) + "</head><body><div class=w>";
    h += "<h1>" + esc(cfg.name) + "</h1><p>Maintenance mode &middot; firmware " FW_VERSION "</p>";
    h += "<p>";
    for (int i = 0; i < doorCount(); i++)
      h += esc(cfg.twoDoors ? (i ? cfg.door2Name : cfg.door1Name) : String("Door")) + ": <b>" +
           String(rawDoor(i) ? "OPEN" : "CLOSED") + "</b><br>";
    h += "Wi-Fi: " + String(WiFi.RSSI()) + " dBm";
    if (!isnan(v)) h += "<br>Battery: " + String(v, 2) + " V (" + String(batteryPct(v)) + "%)";
    h += "<br>Wakes: " + String(rtcWakeCount) + "</p>";
    h += "<a class=b href=/update>Firmware update (.bin)</a>";
    h += "<small>Login: admin / your admin password. Stays awake for 10 minutes.</small></div></body></html>";
    server.send(200, "text/html", h);
  });
  server.begin();
  LOG("MAINTENANCE: open http://%s/  (OTA at /update)", WiFi.localIP().toString().c_str());
  uint32_t t = millis();
  while (millis() - t < MAINT_TIMEOUT_MS) {
    server.handleClient();
    mqtt.loop();
    if (!mqtt.connected()) connectMqtt();
    for (int i = 0; i < doorCount(); i++) {
      if (rawDoor(i) != rtcLastSent[i]) { int d = readDoor(i); if (d != rtcLastSent[i]) publishDoor(i, d); }
    }
    led((millis() / 150) % 8 == 0);                           // short blips
    delay(5);
  }
  server.stop();
  LOG("Maintenance finished");
}

// ======================= Main =======================
bool buttonHeld(uint32_t ms) {
  uint32_t t = millis();
  while (digitalRead(BTN_PIN) == LOW) {
    if (millis() - t >= ms) return true;
    delay(10);
  }
  return false;
}

void setup() {
  uint32_t t0 = millis();
  gpio_deep_sleep_hold_dis();
  gpio_hold_dis((gpio_num_t)DOOR_PIN);                     // release sleep hold
  pinMode(LED_PIN, OUTPUT); led(false);
  pinMode(DOOR_PIN, INPUT_PULLUP);
  pinMode(BTN_PIN, INPUT_PULLUP);
  Serial.begin(115200);
  rtcWakeCount++;

  esp_sleep_wakeup_cause_t cause = esp_sleep_get_wakeup_cause();
  bool powerOn = false;
  switch (cause) {
    case ESP_SLEEP_WAKEUP_GPIO:  wakeReason = "door"; break;
    case ESP_SLEEP_WAKEUP_TIMER: wakeReason = rtcFailCount ? "retry" : "heartbeat"; break;
    default:                     wakeReason = "power_on"; powerOn = true; break;
  }
  if (powerOn) delay(1500);                                   // let USB serial attach for logs

  uint8_t mac[6]; esp_read_mac(mac, ESP_MAC_WIFI_STA);
  char id[16]; snprintf(id, sizeof(id), "door_%02x%02x%02x", mac[3], mac[4], mac[5]);
  devId = id; base = "doorsensor/" + devId;

  loadConfig();
  if (cfg.twoDoors) {
    gpio_hold_dis((gpio_num_t)DOOR2_PIN);                  // release sleep hold
    pinMode(DOOR2_PIN, INPUT_PULLUP);
  }
  LOG("\n== Door sensor %s fw %s | wake: %s #%lu | door 1 %s | door 2 %s ==",
      devId.c_str(), FW_VERSION, wakeReason, rtcWakeCount, readDoor(0) ? "OPEN" : "CLOSED",
      cfg.twoDoors ? (readDoor(1) ? "OPEN" : "CLOSED") : "not fitted");

  if (!cfg.valid()) { LOG("No configuration yet"); runPortal(); }
  if (powerOn && digitalRead(BTN_PIN) == LOW && buttonHeld(3000)) { LOG("Button held"); runPortal(); }

  if (!connectWiFi() || !connectMqtt()) {
    rtcFailCount++;
    if (powerOn) runPortal();                                 // first install / wrong settings
    goSleep(backoffSeconds(rtcFailCount));
  }
  bool needDiscovery = powerOn || rtcFailCount > 0 || cause == ESP_SLEEP_WAKEUP_TIMER;
  rtcFailCount = 0;

  if (needDiscovery) publishDiscovery();
  mqtt.subscribe((base + "/cmd").c_str());
  for (int i = 0; i < doorCount(); i++) publishDoor(i, readDoor(i));   // freshest reading
  publishTele();
  pub(base + "/mode", "sleeping");
  mqttPump(250);                                              // receive retained commands

  if (cmdMaintenance || cmdSetup) clearCmd();
  if (cmdMaintenance) { runMaintenance(); pub(base + "/mode", "sleeping"); }
  if (cmdSetup)       { pub(base + "/mode", "setup"); mqttPump(100); runPortal(); }

  // Door moved while we were awake? Send the new state before sleeping.
  for (int k = 0; k < 3; k++) {
    bool changed = false;
    for (int i = 0; i < doorCount(); i++) {
      int now = readDoor(i);
      if (now != rtcLastSent[i]) { publishDoor(i, now); changed = true; }
    }
    if (!changed) break;
    mqttPump(50);
  }
  disconnectAll();
  LOG("Awake for %lu ms", millis() - t0);
  goSleep(HEARTBEAT_S);
}

void loop() {}   // never reached - everything happens in setup() then deep sleep
