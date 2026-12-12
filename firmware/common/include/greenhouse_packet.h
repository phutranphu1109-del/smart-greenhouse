// F01 / T06 – ESP-NOW packet shared by the soil nodes (sender) and the hub (receiver)
#pragma once
#include <stdint.h>

// Packed so both sides agree on the byte layout no matter how the compiler pads.
typedef struct __attribute__((packed)) {
  uint8_t  node;       
  float    moisture;    
  uint32_t seq;        
  uint32_t fw_version;  
} greenhouse_packet_t;
