// F03 / T04, F01 / T06, F07 / T07 – hub entry point (scaffold; real logic comes in phase 6)
#include <Arduino.h>
#include "greenhouse_packet.h"

#if __has_include("config.h")
#include "config.h"
#else
#include "config.example.h"
#endif

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.printf("Greenhouse hub, fw_version %d, ESP-NOW channel %d\n", FW_VERSION, ESPNOW_CHANNEL);
}

void loop() {
  delay(1000);
}
