# Phase 7 – Soil node firmware + OTA (T06, T14)

Status: **soil node and hub both compile** with the OTA client (2026-11-10). OTA not yet
tested against a real CoreIOT/ThingsBoard (needs device tokens; N07 local ThingsBoard works too).

## Decisions (asked 2026-11-10)

- Soil nodes **join Wi-Fi** (same router, same channel as ESP-NOW) and connect to CoreIOT with
  their own token **only for OTA**; soil data still goes over ESP-NOW.
- **OTA on the hub too**, with the same code: a hub v1.1 carries the retrained `model.h`.
  That makes "OTA ships the retrained model" (F08) true, since the model runs on the hub.

## What's in it

| File | Job |
| --- | --- |
| `firmware/common/library.json` | makes `common/` a PlatformIO library (`lib_deps = symlink://../common`), pulls PubSubClient + ArduinoJson |
| `firmware/common/include/ota_client.h`, `src/ota_client.cpp` | CoreIOT OTA over MQTT (shared by soil nodes + hub) |
| `firmware/soil_node/include/soil_node.h` | module functions + config selection |
| `firmware/soil_node/include/config.example.h` | node id, channel, hub MAC (zeros = broadcast), ADC pin + calibration, Wi-Fi + CoreIOT token, `OTA_TITLE "soil_node"` |
| `firmware/soil_node/src/soil_sensor.cpp` | average 10 ADC samples, map dry→0 %, wet→100 % (capacitive = reversed) |
| `firmware/soil_node/src/espnow_sender.cpp` | peer on channel 0 (= current channel), packet `{node, moisture, seq, fw_version}` |
| `firmware/soil_node/src/main.cpp` | prints version on boot, Wi-Fi (or fixed channel offline), send every 10 s, `ota_loop()` |
| `firmware/soil_node/scripts/use_config.py` | same config.h fix as the hub |
| hub: `config.example.h` (+ COREIOT token, `OTA_TITLE "hub"`), `main.cpp` (`ota_begin/ota_loop`) | hub OTA |

`ota_client.cpp` lives in `firmware/common/src/` instead of `soil_node/src/` because both boards use it.

## How the OTA client works (ThingsBoard firmware API)

1. Connect to CoreIOT (`COREIOT_DEVICE_TOKEN` as MQTT username), publish telemetry
   `current_fw_title`, `current_fw_version` (e.g. `soil_node` / `1.0.0`).
2. Request shared attributes `fw_title, fw_version, fw_size, fw_checksum, fw_checksum_algorithm`
   (`v1/devices/me/attributes/request/1`); updates are also pushed on `v1/devices/me/attributes`.
3. If `fw_title == OTA_TITLE` and `fw_version` ≠ ours → `Update.begin(size)` and download 2 KB
   chunks: publish `v2/fw/request/1/chunk/<n>` (payload "2048"), receive
   `v2/fw/response/1/chunk/<n>`. 10 s timeout, 3 retries per chunk.
4. Hash while writing (mbedtls; MD5/SHA256/SHA384/SHA512 – **choose SHA256** when uploading),
   compare, `Update.end(true)`, report `DOWNLOADING → DOWNLOADED → VERIFIED → UPDATING`, reboot.
5. After reboot the version matches the assigned one → report `UPDATED`.

Versions: build flag `FW_VERSION` is an int (100, 110) so the ESP-NOW packet can carry it;
`fw_version_string(110)` = `"1.1.0"`, which must equal the version typed in CoreIOT.

## OTA demo (T14 evidence)

1. Flash v1.0 by USB (`FW_VERSION=100`), serial shows `Soil node 1, fw_version 100 (1.0.0)`.
2. Set `FW_VERSION=110`, `pio run`, copy `.pio/build/yolo_uno/firmware.bin` → `soil_node_v1.1.bin`.
3. CoreIOT: OTA updates → package title `soil_node`, version `1.1.0`, SHA256, upload; assign to the
   `Soil Node` profile. Serial: `[ota] 1.0.0 -> 1.1.0 …`, progress, reboot, `fw_version 110`.
   The hub page / CoreIOT also show the node's `fw_version` from the ESP-NOW packet.
4. Hub + model: retrain → export → `FW_VERSION=110` in `firmware/hub` → upload as title `hub`,
   assign to profile `Hub Node`. The hub page shows the new `model_version`.
Measure OTA time (start → reboot) for Ch. 4.

## Hardware TODOs

- `SOIL_PIN` and the dry/wet calibration (serial prints the raw value every 10 s).
- Router channel = `ESPNOW_CHANNEL` (both boards warn on boot if not).
- While a node's Wi-Fi reconnects it may scan other channels → a few lost packets; the packet-loss
  counter shows it.
