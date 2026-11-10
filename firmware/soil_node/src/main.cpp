// F01 / T06, F08 / T14 – soil node entry point (scaffold; real logic comes in phase 7)
#include <Arduino.h>
#include "greenhouse_packet.h"

// Use the real config if it exists, otherwise the example, so `pio run` always compiles.
#if __has_include("config.h")
#include "config.h"
#else
#include "config.example.h"
#endif

void setup() {
  Serial.begin(115200);
  delay(500);
  // Printing the version on boot is how we prove an OTA update worked (T14 evidence).
  Serial.printf("Soil node %d, fw_version %d\n", NODE_ID, FW_VERSION);
}

void loop() {
  delay(SEND_INTERVAL_MS);
}
