// F08 / T14 – CoreIOT OTA client (ThingsBoard firmware-over-MQTT API).
// Flow:
//   1. connect to CoreIOT with the device token, report current_fw_title / current_fw_version
//   2. ask for the shared attributes fw_title, fw_version, fw_size, fw_checksum(_algorithm)
//      (CoreIOT sets them when an OTA package is assigned to the device profile, and also
//      pushes them on v1/devices/me/attributes when they change)
//   3. new version for our title -> download in chunks:
//        publish   v2/fw/request/<id>/chunk/<n>   payload = chunk size
//        receive   v2/fw/response/<id>/chunk/<n>  payload = bytes
//   4. check the checksum, Update.end(), reboot. After reboot we report fw_state UPDATED.
#include "ota_client.h"

#include <ArduinoJson.h>
#include <PubSubClient.h>
#include <Update.h>
#include <WiFi.h>
#include "mbedtls/md.h"

static const size_t CHUNK_SIZE = 2048;        // fits the PubSubClient buffer below
static const uint32_t CHUNK_TIMEOUT_MS = 10000;
static const int MAX_RETRIES = 3;
static const int REQUEST_ID = 1;

static WiFiClient net;
static PubSubClient mqtt(net);
static const char *s_host, *s_token, *s_title, *s_version;
static uint16_t s_port;
static uint32_t last_try_ms = 0;
static bool reported_updated = false;

// download state
static bool downloading = false;
static String target_version, checksum, algorithm;
static size_t fw_size = 0, received = 0;
static uint32_t chunk = 0, chunk_sent_ms = 0;
static int retries = 0;
static mbedtls_md_context_t md;

String fw_version_string(uint32_t v) {
  return String(v / 100) + "." + String((v / 10) % 10) + "." + String(v % 10);
}

static void send_state(const char* state, const char* error = nullptr) {
  JsonDocument doc;
  doc["fw_state"] = state;
  if (error) doc["fw_error"] = error;
  char buf[160];
  serializeJson(doc, buf);
  mqtt.publish("v1/devices/me/telemetry", buf);
  Serial.printf("[ota] %s %s\n", state, error ? error : "");
}

static void request_chunk() {
  char topic[64];
  snprintf(topic, sizeof(topic), "v2/fw/request/%d/chunk/%lu", REQUEST_ID, (unsigned long)chunk);
  mqtt.publish(topic, String(CHUNK_SIZE).c_str());
  chunk_sent_ms = millis();
}

static void fail(const char* why) {
  if (downloading) Update.abort();
  if (downloading) mbedtls_md_free(&md);
  downloading = false;
  send_state("FAILED", why);
}

static mbedtls_md_type_t md_type(const String& alg) {
  if (alg == "MD5") return MBEDTLS_MD_MD5;
  if (alg == "SHA256") return MBEDTLS_MD_SHA256;
  if (alg == "SHA384") return MBEDTLS_MD_SHA384;
  if (alg == "SHA512") return MBEDTLS_MD_SHA512;
  return MBEDTLS_MD_NONE;   // CRC32 / MURMUR: not supported, pick SHA256 when uploading
}

static void start_download() {
  mbedtls_md_type_t type = md_type(algorithm);
  if (type == MBEDTLS_MD_NONE) {
    send_state("FAILED", "checksum algorithm not supported, use SHA256");
    return;
  }
  if (!Update.begin(fw_size)) {
    send_state("FAILED", "firmware too big for the OTA partition");
    return;
  }
  mbedtls_md_init(&md);
  mbedtls_md_setup(&md, mbedtls_md_info_from_type(type), 0);
  mbedtls_md_starts(&md);
  downloading = true;
  received = 0;
  chunk = 0;
  retries = 0;
  Serial.printf("[ota] %s -> %s, %u bytes, %s\n", s_version, target_version.c_str(),
                (unsigned)fw_size, algorithm.c_str());
  send_state("DOWNLOADING");
  request_chunk();
}

static void finish_download() {
  unsigned char hash[64];
  mbedtls_md_finish(&md, hash);
  int len = mbedtls_md_get_size(mbedtls_md_info_from_type(md_type(algorithm)));
  mbedtls_md_free(&md);
  downloading = false;
  String hex;
  for (int i = 0; i < len; i++) {
    char b[3];
    snprintf(b, sizeof(b), "%02x", hash[i]);
    hex += b;
  }
  send_state("DOWNLOADED");
  if (!hex.equalsIgnoreCase(checksum)) {
    Update.abort();
    send_state("FAILED", "checksum mismatch");
    return;
  }
  send_state("VERIFIED");
  if (!Update.end(true)) {
    send_state("FAILED", Update.errorString());
    return;
  }
  send_state("UPDATING");
  mqtt.loop();
  delay(500);   // let the last telemetry leave before we reboot
  Serial.println("[ota] rebooting into the new firmware");
  ESP.restart();
}

static void handle_fw_attributes(JsonObject a) {
  if (!a["fw_version"].is<const char*>()) return;
  String title = a["fw_title"] | "";
  String version = a["fw_version"] | "";
  if (title != s_title) return;   // package for another kind of board
  if (version == s_version) {
    if (!reported_updated) {      // we are on the assigned version (e.g. right after OTA)
      send_state("UPDATED");
      reported_updated = true;
    }
    return;
  }
  if (downloading) return;
  target_version = version;
  fw_size = a["fw_size"] | 0;
  checksum = a["fw_checksum"] | "";
  algorithm = a["fw_checksum_algorithm"] | "SHA256";
  if (fw_size > 0) start_download();
}

static void on_message(char* topic, byte* payload, unsigned int len) {
  String t(topic);
  if (t.startsWith("v2/fw/response/")) {
    if (!downloading) return;
    uint32_t n = t.substring(t.lastIndexOf('/') + 1).toInt();
    if (n != chunk) return;               // old duplicate after a retry
    if (len == 0 || Update.write(payload, len) != len) {
      fail("flash write failed");
      return;
    }
    mbedtls_md_update(&md, payload, len);
    received += len;
    chunk++;
    retries = 0;
    if (chunk % 50 == 0) Serial.printf("[ota] %u / %u bytes\n", (unsigned)received, (unsigned)fw_size);
    if (received >= fw_size) finish_download();
    else request_chunk();
    return;
  }
  // attribute response {"shared":{...}} or attribute update {...}
  JsonDocument doc;
  if (deserializeJson(doc, payload, len)) return;
  if (doc["shared"].is<JsonObject>()) handle_fw_attributes(doc["shared"].as<JsonObject>());
  else handle_fw_attributes(doc.as<JsonObject>());
}

static void on_connected() {
  mqtt.subscribe("v1/devices/me/attributes");
  mqtt.subscribe("v1/devices/me/attributes/response/+");
  mqtt.subscribe("v2/fw/response/+/chunk/+");
  JsonDocument doc;
  doc["current_fw_title"] = s_title;
  doc["current_fw_version"] = s_version;
  char buf[128];
  serializeJson(doc, buf);
  mqtt.publish("v1/devices/me/telemetry", buf);
  mqtt.publish("v1/devices/me/attributes/request/1",
               "{\"sharedKeys\":\"fw_title,fw_version,fw_size,fw_checksum,fw_checksum_algorithm\"}");
  Serial.printf("[ota] connected to CoreIOT as %s %s\n", s_title, s_version);
}

void ota_begin(const char* host, uint16_t port, const char* token, const char* title, const char* version) {
  s_host = host;
  s_port = port;
  s_token = token;
  s_title = title;
  s_version = version;
  mqtt.setServer(host, port);
  mqtt.setCallback(on_message);
  mqtt.setBufferSize(CHUNK_SIZE + 128);
}

void ota_loop() {
  if (!mqtt.connected()) {
    if (downloading) fail("connection lost");
    // Retry at most every 10 s so a missing internet doesn't stall loop() (ESP-NOW keeps working).
    if (WiFi.isConnected() && millis() - last_try_ms > 10000) {
      last_try_ms = millis();
      String id = String("ota-") + s_title + "-" + WiFi.macAddress();
      if (mqtt.connect(id.c_str(), s_token, nullptr)) on_connected();
      else Serial.printf("[ota] CoreIOT connect failed rc=%d (token/host?)\n", mqtt.state());
    }
    return;
  }
  mqtt.loop();
  if (downloading && millis() - chunk_sent_ms > CHUNK_TIMEOUT_MS) {
    if (++retries > MAX_RETRIES) fail("chunk timeout");
    else request_chunk();
  }
}

bool ota_busy() { return downloading; }
