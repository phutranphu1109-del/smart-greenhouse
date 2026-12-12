// F01 / T06, F08 / T14 – soil node modules.
#pragma once
#include <Arduino.h>
#include "greenhouse_packet.h"

// scripts/use_config.py defines USE_LOCAL_CONFIG when include/config.h exists
// (__has_include("config.h") doesn't work: ESP-IDF has other config.h files on the path).
#ifdef USE_LOCAL_CONFIG
#include "config.h"
#else
#include "config.example.h"
#endif

// soil_sensor.cpp
int soil_read_raw();                  // average of SOIL_SAMPLES ADC readings
float soil_raw_to_percent(int raw);   // calibration: dry -> 0 %, wet -> 100 %

// espnow_sender.cpp
bool espnow_sender_begin();
bool espnow_send(float moisture);     // fills node, seq, fw_version
uint32_t espnow_seq();
