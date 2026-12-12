// F01 / T06 – receive soil packets over ESP-NOW and keep the last 30 min per pot.
#include <esp_now.h>
#include <WiFi.h>
#include "hub.h"

static void push_reading(PotState& s, float moisture) {
  s.buf[s.head] = {millis(), moisture};
  s.head = (s.head + 1) % POT_BUFFER_SIZE;
  if (s.count < POT_BUFFER_SIZE) s.count++;
}

// Shared by ESP-NOW packets and the sensors wired to the hub (local_sensors.cpp).
void pot_add_reading(int pot, float moisture, uint32_t seq, uint32_t fw_version) {
  PotState& s = pots[pot];
  portENTER_CRITICAL(&pot_mux);
  // Sequence gaps = lost packets (Ch. 4 packet-loss measurement). A smaller seq means the
  // node rebooted (e.g. after OTA), so we just start counting again.
  if (s.received > 0 && seq > s.last_seq + 1) s.lost += seq - s.last_seq - 1;
  s.last_seq = seq;
  s.received++;
  s.fw_version = fw_version;
  push_reading(s, moisture);
  s.fresh = true;
  portEXIT_CRITICAL(&pot_mux);
}

// Runs in the Wi-Fi task, not in loop(): keep it short.
static void on_recv(const uint8_t* mac, const uint8_t* data, int len) {
  if (len != sizeof(greenhouse_packet_t)) return;   // not one of our packets
  greenhouse_packet_t p;
  memcpy(&p, data, sizeof(p));
  if (p.node < 1 || p.node > NUM_POTS) return;
  pot_add_reading(p.node - 1, p.moisture, p.seq, p.fw_version);
}

bool espnow_begin() {
  if (esp_now_init() != ESP_OK) {
    Serial.println("[espnow] init failed");
    return false;
  }
  esp_now_register_recv_cb(on_recv);
  Serial.printf("[espnow] listening, hub MAC %s (put this in the soil nodes' HUB_MAC)\n",
                WiFi.macAddress().c_str());
  return true;
}

Reading latest_reading(int pot, bool* ok) {
  PotState& s = pots[pot];
  portENTER_CRITICAL(&pot_mux);
  *ok = s.count > 0;
  Reading r = *ok ? s.buf[(s.head - 1 + POT_BUFFER_SIZE) % POT_BUFFER_SIZE] : Reading{0, 0};
  portEXIT_CRITICAL(&pot_mux);
  return r;
}
