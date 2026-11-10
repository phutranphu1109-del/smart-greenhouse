// F01 / T06, F08 / T14 – soil node settings. Copy to config.h (gitignored) and edit.
#pragma once

// Which pot this board is. Flash Pot A with 1, Pot B with 2.
#define NODE_ID 1

// ESP-NOW only works if the node uses the same channel as the hub's Wi-Fi.
// Pin your router to this channel.
#define ESPNOW_CHANNEL 6

// Hub MAC address (printed by the hub on boot).
// TODO(verify on hardware)
#define HUB_MAC {0x00, 0x00, 0x00, 0x00, 0x00, 0x00}

// Capacitive soil sensor analog pin. TODO(verify on hardware)
#define SOIL_PIN 1

// Raw ADC readings in dry air and in a glass of water, used to map to 0–100 %.
// TODO(verify on hardware) – calibrate each sensor
#define SOIL_RAW_DRY 3000
#define SOIL_RAW_WET 1200

#define SEND_INTERVAL_MS 10000   // F01: every 10 s

// OTA (T14) needs Wi-Fi + CoreIOT. Open question: OTA on the node or via the hub?
#define WIFI_SSID "your-ssid"
#define WIFI_PASS "your-password"
#define COREIOT_HOST "coreiot.example"
#define COREIOT_PORT 1883
#define COREIOT_DEVICE_TOKEN "put-device-token-here"
