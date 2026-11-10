// F01 / T06 – ESP-NOW packet shared by the soil nodes (sender) and the hub (receiver)
#pragma once
#include <stdint.h>

// Packed so both sides agree on the byte layout no matter how the compiler pads.
typedef struct __attribute__((packed)) {
  uint8_t  node;        // 1 = Pot A, 2 = Pot B
  float    moisture;    // soil moisture in %, already calibrated on the node
  uint32_t seq;         // increments every send; the hub uses gaps to count packet loss
  uint32_t fw_version;  // lets the hub/dashboard show which firmware a node runs after OTA (T14)
} greenhouse_packet_t;
