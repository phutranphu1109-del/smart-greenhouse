// F08 / T14 – CoreIOT (ThingsBoard) OTA over MQTT, used by the soil nodes and the hub.
// The board is a normal (direct) CoreIOT device with its own access token.
#pragma once
#include <Arduino.h>

// title   = OTA package title in CoreIOT, e.g. "soil_node" or "hub"
// version = this firmware's version string, e.g. "1.0.0" (see fw_version_string())
void ota_begin(const char* host, uint16_t port, const char* token, const char* title, const char* version);
void ota_loop();     // call every loop(); never blocks for long
bool ota_busy();     // true while downloading (e.g. skip other heavy work)

// 110 -> "1.1.0" (FW_VERSION build flag is an int so the ESP-NOW packet can carry it)
String fw_version_string(uint32_t v);
