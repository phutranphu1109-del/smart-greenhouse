// F07 / T07 – the hub's own web page (http://greenhouse.local): live values, prediction per pot,
// 4 relay buttons. The page itself is data/index.html on LittleFS (pio run -t uploadfs).
#include <ArduinoJson.h>
#include <ESPAsyncWebServer.h>
#include <LittleFS.h>
#include <WiFi.h>
#include "hub.h"

static AsyncWebServer server(WEB_PORT);

// Async handlers run in another task; PubSubClient is not thread-safe, so the handler only
// queues the command and web_loop() (called from loop()) publishes it.
static volatile bool cmd_pending = false;
static char cmd_method[16];
static bool cmd_on;

static const char* METHODS[4] = {"setPump", "setFan", "setLight", "setMister"};
static const char* NAMES[4] = {"pump", "fan", "light", "mister"};

static void handle_state(AsyncWebServerRequest* req) {
  JsonDocument doc;
  JsonArray arr = doc["pots"].to<JsonArray>();
  for (int p = 0; p < NUM_POTS; p++) {
    bool ok;
    Reading r = latest_reading(p, &ok);
    JsonObject o = arr.add<JsonObject>();
    o["name"] = p == 0 ? "A" : "B";
    if (ok) {
      o["moisture"] = r.moisture;
      o["age_s"] = (millis() - r.ms) / 1000;
    }
    o["prediction"] = label_name(pots[p].label);
    o["confidence"] = pots[p].confidence;
    o["rate"] = pots[p].features[1];
    o["seq"] = pots[p].last_seq;
    o["lost"] = pots[p].lost;
    o["received"] = pots[p].received;
    o["fw_version"] = pots[p].fw_version;
  }
  if (climate.valid) {
    doc["temperature"] = climate.temperature;
    doc["humidity"] = climate.humidity;
    doc["light"] = climate.light;
  }
  JsonObject rel = doc["relays"].to<JsonObject>();
  for (int i = 0; i < 4; i++) rel[NAMES[i]] = relays[i];
  doc["tank_empty"] = tank_empty;
  doc["mqtt"] = mqtt_connected();
  doc["fw_version"] = FW_VERSION;
  doc["model_version"] = model_version();
  doc["inference_us"] = last_inference_us;
  doc["uptime_s"] = millis() / 1000;
  String out;
  serializeJson(doc, out);
  req->send(200, "application/json", out);
}

static void handle_relay(AsyncWebServerRequest* req) {
  // POST /api/relay?name=pump&on=1
  if (!req->hasParam("name") || !req->hasParam("on")) {
    req->send(400, "text/plain", "need name and on");
    return;
  }
  String name = req->getParam("name")->value();
  for (int i = 0; i < 4; i++) {
    if (name == NAMES[i]) {
      strncpy(cmd_method, METHODS[i], sizeof(cmd_method));
      cmd_on = req->getParam("on")->value() == "1";
      cmd_pending = true;
      req->send(200, "application/json", "{\"queued\":true}");
      return;
    }
  }
  req->send(404, "text/plain", "unknown relay");
}

void web_begin() {
  if (!LittleFS.begin(true)) Serial.println("[web] LittleFS mount failed (run: pio run -t uploadfs)");
  server.on("/api/state", HTTP_GET, handle_state);
  server.on("/api/relay", HTTP_POST, handle_relay);
  server.serveStatic("/", LittleFS, "/").setDefaultFile("index.html");
  server.onNotFound([](AsyncWebServerRequest* r) { r->send(404, "text/plain", "not found"); });
  server.begin();
  Serial.printf("[web] http://%s/  or  http://%s.local/\n", WiFi.localIP().toString().c_str(), MDNS_NAME);
}

void web_loop() {
  if (!cmd_pending) return;
  cmd_pending = false;
  if (!mqtt_connected()) {
    Serial.println("[web] button ignored: no MQTT (gateway offline)");
    return;
  }
  mqtt_send_command(cmd_method, cmd_on);
  Serial.printf("[web] %s(%s) -> gateway\n", cmd_method, cmd_on ? "true" : "false");
}
