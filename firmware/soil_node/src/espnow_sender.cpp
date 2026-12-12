// F01 / T06 – send greenhouse_packet_t to the hub over ESP-NOW with a sequence number.
#include <WiFi.h>
#include <esp_now.h>
#include "soil_node.h"

static uint8_t hub_mac[6] = HUB_MAC;
static uint32_t seq = 0;

static void on_sent(const uint8_t* mac, esp_now_send_status_t status) {
  // SUCCESS only means the hub's radio acked it (unicast); broadcast is always "success".
  if (status != ESP_NOW_SEND_SUCCESS) Serial.println("[espnow] send failed (hub off / wrong channel?)");
}

bool espnow_sender_begin() {
  if (esp_now_init() != ESP_OK) {
    Serial.println("[espnow] init failed");
    return false;
  }
  esp_now_register_send_cb(on_sent);

  bool all_zero = true;
  for (int i = 0; i < 6; i++) all_zero &= hub_mac[i] == 0;
  if (all_zero) memset(hub_mac, 0xFF, 6);   // no MAC configured -> broadcast

  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, hub_mac, 6);
  peer.channel = 0;          // 0 = the current Wi-Fi channel (router's, or ESPNOW_CHANNEL offline)
  peer.encrypt = false;
  if (esp_now_add_peer(&peer) != ESP_OK) {
    Serial.println("[espnow] add peer failed");
    return false;
  }
  Serial.printf("[espnow] sending to %02X:%02X:%02X:%02X:%02X:%02X\n", hub_mac[0], hub_mac[1],
                hub_mac[2], hub_mac[3], hub_mac[4], hub_mac[5]);
  return true;
}

bool espnow_send(float moisture) {
  greenhouse_packet_t p;
  p.node = NODE_ID;
  p.moisture = moisture;
  p.seq = ++seq;             // the hub counts gaps in seq as lost packets
  p.fw_version = FW_VERSION;
  return esp_now_send(hub_mac, (const uint8_t*)&p, sizeof(p)) == ESP_OK;
}

uint32_t espnow_seq() { return seq; }
