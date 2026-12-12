// F03 / T04, F01 / T06, F07 / T07 – hub settings. Copy to config.h (gitignored) and edit.
#pragma once

#define WIFI_SSID "your-ssid"
#define WIFI_PASS "your-password"

// Must equal the router channel, otherwise ESP-NOW packets from the nodes are lost.
// The hub prints the real channel on boot and warns if it differs.
#define ESPNOW_CHANNEL 6

// Local Mosquitto broker on the gateway laptop/Pi (not CoreIOT).
#define MQTT_HOST "192.168.1.100"   // TODO(verify on hardware) – gateway IP
#define MQTT_PORT 1883
#define MQTT_CLIENT_ID "greenhouse-hub"
#define TASMOTA_TOPIC "greenhouse"   // same topic as set on the relay board

#define MDNS_NAME "greenhouse"       // page at http://greenhouse.local
#define WEB_PORT 80                  // T07 local page

#define INFERENCE_INTERVAL_MS 60000  // F03: predict every 60 s
#define STATUS_INTERVAL_MS 60000     // hub status to the gateway
#define BUFFER_MINUTES 30            // history kept for the "change over 30 min" feature
#define NUM_POTS 2                   // node 1 = Pot A, node 2 = Pot B

// Sensors wired to the hub board itself (Yolo:Bit kit, pins in common/board_pins.h):
// soil probe = Pot A, light sensor = climate light. Pot B still comes over ESP-NOW (or the simulator).
#define USE_LOCAL_SENSORS 0
#define USE_ESPNOW 1                 // 0 = no soil nodes yet
#define LOCAL_READ_INTERVAL_MS 10000 // same pace as a soil node (F01)
// OhStem two-prong probe on the Yolo:Bit, measured 2026-11-16: air 0, tap water ~2000,
// freshly watered soil ~2900. It measures conductivity, so use a just-watered pot as 100 %.
#define SOIL_RAW_DRY 0
#define SOIL_RAW_WET 2900
#define LIGHT_LUX_PER_COUNT 0.25f    // TODO(verify on hardware) – compare with a phone lux-meter app
#define LCD_I2C_ADDR 0x21            // OhStem LCD1602 (found with tools/pin_finder)
#define USE_LOCAL_ACTUATORS 0        // 1 = fan + RGB grow LED on the hub board answer as Tasmota relays 2 + 3
#define GROW_LED_COUNT 25            // covers the RGB module and the 5x5 grid; extra data is harmless
// Grow light rule (same as rules.txt): on in the day below 200 lux, off at night or above 700 lux.
#define AUTO_LIGHT 0
#define AUTO_LIGHT_ON_LUX 200
#define AUTO_LIGHT_OFF_LUX 700
#define DAY_START_HOUR 6
#define DAY_END_HOUR 18

// OTA (F08 / T14): the hub is also a direct CoreIOT device ("Hub Node", its own token), so a
// retrained model.h can be shipped as a new hub firmware. Data still goes through the gateway.
#define COREIOT_HOST "coreiot.example"
#define COREIOT_PORT 1883
#define COREIOT_DEVICE_TOKEN "put-hub-device-token-here"
#define OTA_TITLE "hub"              // must equal the OTA package title in CoreIOT

// Time zone for timestamps (Vietnam = UTC+7)
#define GMT_OFFSET_S (7 * 3600)
#define NTP_SERVER "pool.ntp.org"
