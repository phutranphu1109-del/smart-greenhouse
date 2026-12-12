// F01 / T06, F03 / T04, F07 / T07 – hub: ESP-NOW receive -> TinyML prediction -> MQTT + web page.
#include <ESPmDNS.h>
#include <WiFi.h>
#include <esp_wifi.h>
#include "hub.h"
#include "ota_client.h"

static String version;   // "1.0.0", must outlive ota_begin()

PotState pots[NUM_POTS];
portMUX_TYPE pot_mux = portMUX_INITIALIZER_UNLOCKED;
Climate climate;
bool relays[4] = {false, false, false, false};
bool tank_empty = false;
uint32_t last_pump_ms = 0;
uint32_t last_inference_us = 0;

static uint32_t last_inference_ms = 0, last_status_ms = 0;
static bool first_inference_done = false;

static void wifi_begin() {
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);          // modem sleep makes ESP-NOW drop packets
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.printf("[wifi] connecting to %s", WIFI_SSID);
  for (int i = 0; i < 40 && !WiFi.isConnected(); i++) {
    delay(500);
    Serial.print(".");
  }
  Serial.println();
  if (WiFi.isConnected()) {
    Serial.printf("[wifi] %s, channel %d\n", WiFi.localIP().toString().c_str(), WiFi.channel());
    if (WiFi.channel() != ESPNOW_CHANNEL)
      Serial.printf("[wifi] WARNING router is on channel %d but ESPNOW_CHANNEL=%d: soil nodes "
                    "won't be heard. Pin the router channel or change the config.\n",
                    WiFi.channel(), ESPNOW_CHANNEL);
  } else {
    // No router: still listen to the soil nodes on the agreed channel (offline mode).
    Serial.println("[wifi] not connected, ESP-NOW only");
    esp_wifi_set_channel(ESPNOW_CHANNEL, WIFI_SECOND_CHAN_NONE);
  }
}

static void predict_all() {
  for (int p = 0; p < NUM_POTS; p++) {
    float x[6];
    if (!build_features(p, x)) continue;
    float conf;
    int label = run_inference(x, &conf);
    if (label < 0) continue;
    portENTER_CRITICAL(&pot_mux);
    pots[p].label = label;
    pots[p].confidence = conf;
    memcpy(pots[p].features, x, sizeof(x));
    portEXIT_CRITICAL(&pot_mux);
    Serial.printf("[ml] pot %c: m=%.1f rate=%.2f T=%.1f H=%.0f L=%.0f min=%.0f -> %s (%.2f) %lu us\n",
                  'A' + p, x[0], x[1], x[2], x[3], x[4], x[5], label_name(label), conf,
                  (unsigned long)last_inference_us);
    first_inference_done = true;
  }
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.printf("\nGreenhouse hub, fw_version %d, ESP-NOW channel %d\n", FW_VERSION, ESPNOW_CHANNEL);
  wifi_begin();
#if USE_ESPNOW
  espnow_begin();
#endif
  local_sensors_begin();
  actuators_begin();
  inference_begin();
  mqtt_begin();
  web_begin();
  if (MDNS.begin(MDNS_NAME)) MDNS.addService("http", "tcp", WEB_PORT);
  configTime(GMT_OFFSET_S, 0, NTP_SERVER);   // timestamps for latency measurement
  version = fw_version_string(FW_VERSION);
  ota_begin(COREIOT_HOST, COREIOT_PORT, COREIOT_DEVICE_TOKEN, OTA_TITLE, version.c_str());
}

void loop() {
  ota_loop();
  if (ota_busy()) return;   // a download needs the CPU + network; resume after reboot
  mqtt_loop();
  web_loop();
  local_sensors_loop();

  // Forward each new soil packet right away (F01: every 10 s) with the latest prediction.
  for (int p = 0; p < NUM_POTS; p++) {
    bool fresh;
    portENTER_CRITICAL(&pot_mux);
    fresh = pots[p].fresh;
    pots[p].fresh = false;
    portEXIT_CRITICAL(&pot_mux);
    if (fresh) {
      bool ok;
      Reading r = latest_reading(p, &ok);
      Serial.printf("[pot] %c: %.1f %% seq %lu lost %lu fw %lu\n", 'A' + p, r.moisture,
                    (unsigned long)pots[p].last_seq, (unsigned long)pots[p].lost,
                    (unsigned long)pots[p].fw_version);
      mqtt_publish_pot(p);
    }
  }

  // F03: predict every 60 s (and as soon as we have data after boot).
  if (millis() - last_inference_ms > INFERENCE_INTERVAL_MS || !first_inference_done) {
    if (millis() - last_inference_ms > 2000) {   // don't spin while waiting for first data
      last_inference_ms = millis();
      predict_all();
    }
  }
  if (millis() - last_status_ms > STATUS_INTERVAL_MS) {
    last_status_ms = millis();
    mqtt_publish_status();
  }
  delay(5);
}
