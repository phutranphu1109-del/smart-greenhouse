// F03 / T04, F01 / T06, F07 / T07 – hub settings. Copy to config.h (gitignored) and edit.
#pragma once

#define WIFI_SSID "your-ssid"
#define WIFI_PASS "your-password"

// Must equal the router channel, otherwise ESP-NOW packets from the nodes are lost.
#define ESPNOW_CHANNEL 6

// Local Mosquitto broker on the gateway laptop/Pi (not CoreIOT).
#define MQTT_HOST "192.168.1.100"   // TODO(verify on hardware) – gateway IP
#define MQTT_PORT 1883
#define MQTT_CLIENT_ID "greenhouse-hub"

#define INFERENCE_INTERVAL_MS 60000  // F03: predict every 60 s
#define BUFFER_MINUTES 30            // history kept for the "change over 30 min" feature
#define WEB_PORT 80                  // T07 local page
