// F01 / T06, F08 / T14 – soil node: read the soil every 10 s, send it to the hub over ESP-NOW,
// and check CoreIOT for new firmware (OTA).
#include <WiFi.h>
#include <esp_wifi.h>
#include "ota_client.h"
#include "soil_node.h"

static String version;
static uint32_t last_send_ms = 0;

void setup() {
  Serial.begin(115200);
  delay(500);
  version = fw_version_string(FW_VERSION);
  // Printing the version on boot is how we prove an OTA update worked (T14 evidence).
  Serial.printf("\nSoil node %d, fw_version %d (%s)\n", NODE_ID, FW_VERSION, version.c_str());

  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  for (int i = 0; i < 30 && !WiFi.isConnected(); i++) delay(500);
  if (WiFi.isConnected()) {
    Serial.printf("[wifi] connected, channel %d\n", WiFi.channel());
    if (WiFi.channel() != ESPNOW_CHANNEL)
      Serial.printf("[wifi] WARNING router channel %d != ESPNOW_CHANNEL %d\n", WiFi.channel(), ESPNOW_CHANNEL);
  } else {
    // No Wi-Fi: no OTA, but keep sending soil data on the agreed channel.
    Serial.println("[wifi] not connected, ESP-NOW only");
    esp_wifi_set_channel(ESPNOW_CHANNEL, WIFI_SECOND_CHAN_NONE);
  }
  analogReadResolution(12);
  espnow_sender_begin();
  ota_begin(COREIOT_HOST, COREIOT_PORT, COREIOT_DEVICE_TOKEN, OTA_TITLE, version.c_str());
}

void loop() {
  ota_loop();
  if (ota_busy()) return;   // don't interrupt a download with ADC reads + sends

  if (millis() - last_send_ms >= SEND_INTERVAL_MS) {
    last_send_ms = millis();
    int raw = soil_read_raw();
    float pct = soil_raw_to_percent(raw);
    bool ok = espnow_send(pct);
    // raw is printed so you can read the dry/wet calibration values off the serial monitor
    Serial.printf("[soil] raw %d -> %.1f %%, seq %lu %s\n", raw, pct, (unsigned long)espnow_seq(),
                  ok ? "sent" : "SEND ERROR");
  }
}
