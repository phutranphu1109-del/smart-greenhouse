// F01 / T06, F08 / T14 – soil node settings. Copy to config.h (gitignored) and edit.
#pragma once

// Which pot this board is. Flash Pot A with 1, Pot B with 2.
#define NODE_ID 1

// ESP-NOW only works if the node uses the same channel as the hub's Wi-Fi.
// Pin your router to this channel.
#define ESPNOW_CHANNEL 6

// Hub MAC address (printed by the hub on boot). All zeros = broadcast to every hub on the
// channel, which works out of the box; set the real MAC to send only to our hub.
// TODO(verify on hardware)
#define HUB_MAC {0x00, 0x00, 0x00, 0x00, 0x00, 0x00}

// Capacitive soil sensor analog pin (must be an ADC1 pin: ADC2 can't be used with Wi-Fi on).
// TODO(verify on hardware) – which YoloUNO Grove port the sensor is on
#if defined(BOARD_YOLO_BIT_CLASSIC)
#define SOIL_PIN 33   // classic-ESP32 Yolo:Bit, side port P1 (verified 2026-12-11: dry 0, held ~2000)
#else
#define SOIL_PIN 1
#endif

// Raw ADC readings in dry air and in a glass of water, used to map to 0–100 %.
// TODO(verify on hardware) – calibrate each sensor (the node prints the raw value every send)
#define SOIL_RAW_DRY 3000
#define SOIL_RAW_WET 1200
#define SOIL_SAMPLES 10          // average 10 readings to smooth ADC noise

#define SEND_INTERVAL_MS 10000   // F01: every 10 s

// OTA (T14): the node also joins Wi-Fi and connects to CoreIOT with its own device token,
// only for firmware updates (the soil data still goes over ESP-NOW).
#define WIFI_SSID "your-ssid"
#define WIFI_PASS "your-password"
#define COREIOT_HOST "coreiot.example"
#define COREIOT_PORT 1883
#define COREIOT_DEVICE_TOKEN "put-device-token-here"
#define OTA_TITLE "soil_node"    // must equal the OTA package title in CoreIOT
