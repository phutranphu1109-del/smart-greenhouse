// F03, F07 / T04, T07 – MQTT link to the gateway's local broker.
// Publishes the pots (+ prediction) and hub status; listens to Tasmota for the climate inputs
// the model needs and for the pump state (minutes since watering).
// Topic contract: docs/progress/phase2_simulator_gateway.md
#include <ArduinoJson.h>
#include <PubSubClient.h>
#include <WiFi.h>
#include <time.h>
#include "hub.h"

static WiFiClient net;
static PubSubClient mqtt(net);
static uint32_t last_try_ms = 0;
static const char* POT_TOPICS[NUM_POTS] = {"greenhouse/hub/pot/A", "greenhouse/hub/pot/B"};

static void on_message(char* topic, byte* payload, unsigned int len) {
  String t(topic);
  String body;
  body.reserve(len);
  for (unsigned int i = 0; i < len; i++) body += (char)payload[i];

  if (t == "tele/" TASMOTA_TOPIC "/SENSOR") {
    JsonDocument doc;
    if (deserializeJson(doc, body)) return;
    if (doc["SHT3X"]["Temperature"].is<float>()) {
      climate.temperature = doc["SHT3X"]["Temperature"];
      climate.humidity = doc["SHT3X"]["Humidity"] | climate.humidity;
      climate.valid = true;
    }
    if (doc["BH1750"]["Illuminance"].is<float>()) climate.light = doc["BH1750"]["Illuminance"];
  } else if (t.startsWith("stat/" TASMOTA_TOPIC "/POWER")) {
    int n = t.substring(t.length() - 1).toInt();     // POWER1..4
    if (n >= 1 && n <= 4) {
      bool on = body == "ON";
      if (n == 1 && on && !relays[0]) last_pump_ms = millis();  // a watering just started
      relays[n - 1] = on;
    }
  } else if (t == "greenhouse/alarm") {
    tank_empty = body == "tank_empty";
  } else if (t.startsWith("cmnd/" TASMOTA_TOPIC "/Power")) {
    // A relay command meant for Tasmota; the hub answers for the relays wired to it.
    actuators_command(t.substring(t.lastIndexOf("Power") + 5).toInt(), body);
  }
}

// Same answer Tasmota gives after switching a relay.
void mqtt_publish_relay(int relay, bool on) {
  if (!mqtt.connected()) return;
  char topic[40];
  snprintf(topic, sizeof(topic), "stat/" TASMOTA_TOPIC "/POWER%d", relay);
  mqtt.publish(topic, on ? "ON" : "OFF");
}

void mqtt_begin() {
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setCallback(on_message);
  mqtt.setBufferSize(512);   // Tasmota SENSOR JSON is bigger than the 256-byte default
}

bool mqtt_connected() { return mqtt.connected(); }

void mqtt_loop() {
  if (!mqtt.connected() && WiFi.isConnected() && millis() - last_try_ms > 5000) {
    last_try_ms = millis();   // don't block loop() retrying: ESP-NOW + web keep working
    if (mqtt.connect(MQTT_CLIENT_ID)) {
      Serial.println("[mqtt] connected");
      mqtt.subscribe("tele/" TASMOTA_TOPIC "/SENSOR");
      mqtt.subscribe("stat/" TASMOTA_TOPIC "/+");
      mqtt.subscribe("greenhouse/alarm");
#if USE_LOCAL_ACTUATORS
      mqtt.subscribe("cmnd/" TASMOTA_TOPIC "/+");   // relay commands for the fan + grow LED here
      actuators_report();                           // tell the gateway their current state
#endif
      mqtt.publish("cmnd/" TASMOTA_TOPIC "/State", "");   // ask Tasmota for the relay states
    } else {
      Serial.printf("[mqtt] connect failed rc=%d\n", mqtt.state());
    }
  }
  mqtt.loop();
}

static uint64_t epoch_ms() {
  struct timeval tv;
  gettimeofday(&tv, nullptr);
  if (tv.tv_sec < 1700000000) return 0;   // NTP not synced yet
  return (uint64_t)tv.tv_sec * 1000 + tv.tv_usec / 1000;
}

void mqtt_publish_pot(int pot) {
  bool ok;
  Reading r = latest_reading(pot, &ok);
  if (!ok || !mqtt.connected()) return;
  PotState& s = pots[pot];
  JsonDocument doc;
  doc["node"] = pot + 1;
  doc["moisture"] = roundf(r.moisture * 10) / 10;
  if (s.label >= 0) {
    doc["prediction"] = label_name(s.label);
    doc["confidence"] = roundf(s.confidence * 100) / 100;
  }
  doc["seq"] = s.last_seq;
  doc["fw_version"] = s.fw_version;
  doc["lost"] = s.lost;
  uint64_t ms = epoch_ms();
  if (ms) doc["sent_ms"] = ms;   // for the latency measurement (tools/measure_latency.py)
  char buf[256];
  size_t n = serializeJson(doc, buf);
  mqtt.publish(POT_TOPICS[pot], (const uint8_t*)buf, n, false);
}

void mqtt_publish_status() {
  if (!mqtt.connected()) return;
  JsonDocument doc;
  doc["fw_version"] = FW_VERSION;
  doc["model_version"] = model_version();
  doc["uptime_s"] = millis() / 1000;
  doc["rssi"] = WiFi.RSSI();
  doc["wifi_channel"] = WiFi.channel();
  doc["inference_us"] = last_inference_us;
  doc["free_heap"] = ESP.getFreeHeap();
  char buf[256];
  size_t n = serializeJson(doc, buf);
  mqtt.publish("greenhouse/hub/status", (const uint8_t*)buf, n, false);
}

// Light sensor on the hub board: same topic + JSON as Tasmota's BH1750, so the gateway,
// CoreIOT and the data collector treat it like the relay board's sensor.
void mqtt_publish_light(float lux) {
  if (!mqtt.connected()) return;
  char buf[64];
  snprintf(buf, sizeof(buf), "{\"BH1750\":{\"Illuminance\":%d}}", (int)lux);
  mqtt.publish("tele/" TASMOTA_TOPIC "/SENSOR", buf);
}

// Hub page button -> gateway (which applies the pump timer / tank block, then tells Tasmota).
void mqtt_send_command(const char* method, bool on) {
  char buf[64];
  snprintf(buf, sizeof(buf), "{\"method\":\"%s\",\"params\":%s}", method, on ? "true" : "false");
  mqtt.publish("greenhouse/hub/cmd", buf);
}
