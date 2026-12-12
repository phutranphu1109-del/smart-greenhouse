// F01 / T06, F03 / T04, F07 / T07 – shared state + module functions of the hub.
// Each module (.cpp) owns one job; they share the globals declared here (defined in main.cpp).
#pragma once
#include <Arduino.h>
#include "greenhouse_packet.h"

// Use the real (gitignored) config if it exists, otherwise the example, so `pio run` always
// compiles. scripts/use_config.py defines USE_LOCAL_CONFIG when include/config.h exists.
#ifdef USE_LOCAL_CONFIG
#include "config.h"
#else
#include "config.example.h"
#endif

// Older config.h files don't have these yet.
#ifndef USE_LOCAL_SENSORS
#define USE_LOCAL_SENSORS 0   // 1 = soil + light sensors wired to the hub board itself
#endif
#ifndef USE_ESPNOW
#define USE_ESPNOW 1          // 0 = no soil nodes, don't start ESP-NOW
#endif
#ifndef USE_LOCAL_ACTUATORS
#define USE_LOCAL_ACTUATORS 0 // 1 = fan wired to the hub board stands in for Tasmota relay 2
#endif
#ifndef AUTO_LIGHT
#define AUTO_LIGHT 0          // 1 = grow light rule runs on the hub (needs USE_LOCAL_ACTUATORS)
#endif
#define FAN_RELAY 2           // Tasmota relay numbers: pump 1, fan 2, light 3, mister 4
#define LIGHT_RELAY 3

// 30 min of soil readings at 1 every 10 s = 180; a bit of spare room.
#define POT_BUFFER_SIZE 200

struct Reading {
  uint32_t ms;       // millis() when received
  float moisture;
};

struct PotState {
  Reading buf[POT_BUFFER_SIZE];   // ring buffer, filled by the ESP-NOW callback
  int head = 0, count = 0;
  uint32_t last_seq = 0, received = 0, lost = 0;
  uint32_t fw_version = 0;        // the soil node's firmware (shows OTA result, T14)
  bool fresh = false;             // new packet not yet forwarded over MQTT
  // filled by inference:
  int label = -1;                 // index into MODEL_LABELS, -1 = no prediction yet
  float confidence = 0;
  float features[6] = {0};        // raw (not normalised) inputs, shown on the web page
};

struct Climate {
  bool valid = false;
  float temperature = 0, humidity = 0, light = 0;
};

extern PotState pots[NUM_POTS];
extern portMUX_TYPE pot_mux;      // protects pots[] (ESP-NOW callback runs in the Wi-Fi task)
extern Climate climate;
extern bool relays[4];            // pump, fan, light, mister (from Tasmota stat messages)
extern bool tank_empty;
extern uint32_t last_pump_ms;     // 0 = never watered since boot
extern uint32_t last_inference_us;

// espnow_receiver.cpp (T06)
bool espnow_begin();
void pot_add_reading(int pot, float moisture, uint32_t seq, uint32_t fw_version);
Reading latest_reading(int pot, bool* ok);

// local_sensors.cpp (F01, F02 – sensors on the hub board itself)
void local_sensors_begin();
void local_sensors_loop();

// actuators.cpp (F04 – fan + grow LED on the hub board, answer like Tasmota relays 2 and 3)
void actuators_begin();
bool actuators_command(int relay, const String& payload);
void actuators_report();
void actuators_auto_light(float lux);

// feature_builder.cpp (T04)
bool build_features(int pot, float out[6]);

// inference.cpp (T04)
bool inference_begin();
int run_inference(const float raw[6], float* confidence);
const char* label_name(int label);
long model_version();

// mqtt_link.cpp (T07 commands, gateway link)
void mqtt_begin();
void mqtt_loop();
bool mqtt_connected();
void mqtt_publish_pot(int pot);
void mqtt_publish_status();
void mqtt_publish_light(float lux);
void mqtt_publish_relay(int relay, bool on);
void mqtt_send_command(const char* method, bool on);

// web_server.cpp (T07)
void web_begin();
void web_loop();   // sends button commands queued by the async web handlers
