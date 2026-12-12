# Smart Greenhouse – HCMUT IoT Course Project (Semester 261)

An indoor greenhouse (2 pots) that waters, cools and lights itself, built on **CoreIOT** with
the **IoT Gateway model**. A TinyML model on the hub predicts when each pot needs water.

Full design: [docs/PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md) · Repo layout:
[docs/Project_File_Tree.md](docs/Project_File_Tree.md) · What each part does and how:
[docs/progress/](docs/progress/README.md) · New to the project:
[docs/BEGINNER_GUIDE.md](docs/BEGINNER_GUIDE.md) · Flashing real boards:
[docs/HARDWARE_SETUP.md](docs/HARDWARE_SETUP.md)

> This README is **report Chapter 6 – Source Code User Guide**.

```
[Soil node A] [Soil node B] --ESP-NOW--> [Hub: TinyML + web page] --MQTT--> [Gateway PC/Pi] <--MQTT--> [CoreIOT]
                                                                            |  Mosquitto, Flask page, forecast
                                         [Relay board: Tasmota, SHT30, BH1750, 4 relays] <--MQTT--+
```

## 1. Environment

| Part | Needs |
| --- | --- |
| Firmware (soil nodes, hub) | VS Code + PlatformIO (Core 6.x), 3× YoloUNO ESP32-S3 |
| Relay board | Tasmota on the lab ESP32 4-relay board, SHT30 + BH1750 (I2C), pump, fan, LED strip, mister, float switch |
| Gateway | Python **3.12**, Mosquitto 2.x, laptop or Raspberry Pi on the same Wi-Fi |
| AI tool | Python 3.12, TensorFlow 2.x, Streamlit |
| Cloud | a CoreIOT account (ThingsBoard-based), or the local ThingsBoard in `bonus/thingsboard-local` |

Board: `boards/yolo_uno.json` is the YoloUNO definition from the course sample project
(ESP32-S3, 8 MB flash), env `yolo_uno`. If it ever fails, set `board = esp32-s3-devkitc-1`.
Platform is pinned to `espressif32@^6.9.0` (Arduino core 2.0.x) because
`TensorFlowLite_ESP32@1.0.0` doesn't build on core 3.x.

## 2. Install

```bash
git clone https://github.com/phutranphu1109-del/smart-greenhouse.git
cd smart-greenhouse
py -3.12 -m venv .venv && .venv\Scripts\activate     # Linux/macOS: python3.12 -m venv .venv && source .venv/bin/activate
pip install -r gateway/requirements.txt -r ai/requirements.txt
```

**Mosquitto** (local broker): Windows `winget install EclipseFoundation.Mosquitto` (run as admin)
or the installer from mosquitto.org; Pi/Linux `sudo apt install mosquitto mosquitto-clients`.
Run it with our config, which opens port 1883 on the LAN (Mosquitto 2 is localhost-only by default):

```bash
mosquitto -c gateway/mosquitto.conf -v
```
No Mosquitto? `pip install amqtt` and `amqtt -c tools/test_broker.yaml` works for testing.

## 3. Configuration

Copy each example file and fill it in. The real files are gitignored – never commit them.

| Copy | To | What to set |
| --- | --- | --- |
| `firmware/soil_node/include/config.example.h` | `config.h` | `NODE_ID` (1 = Pot A, 2 = Pot B), `ESPNOW_CHANNEL`, `HUB_MAC`, `SOIL_PIN` + dry/wet calibration, Wi-Fi, CoreIOT host + **soil node device token** |
| `firmware/hub/include/config.example.h` | `config.h` | Wi-Fi, `ESPNOW_CHANNEL`, `MQTT_HOST` = gateway IP, CoreIOT host + **hub device token** |
| `gateway/config.example.yaml` | `gateway/config.yaml` | `coreiot.host` + **gateway token**, local broker |
| `.env.example` | `.env` | Telegram bot, CoreIOT login for the measurement tools, N07 DB password |
| Tasmota | console | `firmware/relay_board_tasmota/setup_commands.txt` (MQTT host = gateway IP) |

**Wi-Fi channel:** ESP-NOW and Wi-Fi share the radio. Pin the router to one channel (e.g. 6) and
set the same `ESPNOW_CHANNEL` on all boards; hub and nodes print a warning on boot if they differ.

**CoreIOT tokens** (details in [coreiot/README.md](coreiot/README.md)):
1. Device `Greenhouse Gateway` with **Is gateway** ticked → token into `gateway/config.yaml`.
   Child devices Pot A, Pot B, Climate, Relays, Hub are created by the gateway itself.
2. Direct devices `Soil Node A`, `Soil Node B` (profile `Soil Node`) and `Hub Node`
   (profile `Hub Node`) → their tokens into the firmware `config.h` files (used for OTA only).
3. Rule chain, dashboard, alarms and OTA packages: follow `coreiot/README.md`.

## 4. Build and flash

```bash
cd firmware/soil_node && pio run                  # compile (no board needed)
cd firmware/soil_node && pio run -t upload        # flash each node (change NODE_ID for the 2nd)
cd firmware/hub       && pio run -t upload
cd firmware/hub       && pio run -t uploadfs      # web page in data/ -> LittleFS
```

New TinyML model: `streamlit run ai/data_tool/app.py` (Record → Label → Train → Export), which
writes `firmware/hub/include/model.h`; then rebuild the hub. OTA images: bump `FW_VERSION` in
`platformio.ini` (100 = 1.0.0, 110 = 1.1.0), `pio run`, upload `.pio/build/yolo_uno/firmware.bin`
to CoreIOT (see `coreiot/README.md` §5).

Tasmota: flash with https://tasmota.github.io/install/, then
[firmware/relay_board_tasmota/README.md](firmware/relay_board_tasmota/README.md).

## 5. Power-on order

1. Router (fixed channel) and the gateway laptop/Pi: `mosquitto -c gateway/mosquitto.conf`
2. Gateway: `python -m gateway.main` (from the repo root)
3. Relay board (Tasmota)
4. Hub
5. Soil nodes

## 6. Verify

| Step | You should see |
| --- | --- |
| Gateway | `connected to local broker`, `connected to CoreIOT …`; page http://<gateway-ip>:5000 shows "CoreIOT connected" |
| Tasmota | `mosquitto_sub -t "tele/greenhouse/#" -v` → SENSOR with `SHT3X` + `BH1750` every 30 s |
| Hub serial | `[wifi] … channel 6`, `[espnow] listening, hub MAC …`, `[ml] model 3544 bytes…`, every 60 s `[ml] pot A: … -> ok (0.97) … us` |
| Soil node serial | `Soil node 1, fw_version 100 (1.0.0)`, every 10 s `[soil] raw 2100 -> 50.0 %, seq 12 sent` |
| Hub page | http://greenhouse.local – pots, predictions, climate, 4 buttons |
| CoreIOT | child devices under the gateway, live dashboard, switches click the relays |
| Tests | `python -m pytest gateway/tests` → all pass |

### Without hardware

```bash
mosquitto -c gateway/mosquitto.conf          # terminal 1
python tools/simulator.py                    # terminal 2: fake hub + 2 soil nodes + Tasmota (1 s = 1 min)
python -m gateway.main                       # terminal 3: gateway page http://localhost:5000
python tools/hub_page_preview.py             # optional: the hub page on http://localhost:8080
```
Test without a CoreIOT account: run a second broker on 1884 (`tools/test_broker.yaml`), set
`coreiot: {host: localhost, port: 1884}` and watch with `python tools/fake_coreiot.py`.
Simulator controls: `mosquitto_pub -t sim/greenhouse/heat -m on` (hot, fan + alarm),
`-t sim/greenhouse/tank -m empty` (tank alarm), `-t sim/greenhouse/dry -m A` (pot A dries fast).

### Measurements (report Chapter 4)

`python tools/packet_loss.py --minutes 60 --label "2 m"` and
`python tools/measure_latency.py local-rpc|rpc|sensor|alarm` – see
[docs/progress/phase9_measurement_tools.md](docs/progress/phase9_measurement_tools.md).

## Team

2 members – split below is a suggestion, edit it to match the task assignment table.

| Member | Part | Elements |
| --- | --- | --- |
| 1 | Relay board + Tasmota, soil nodes, hub firmware, ESP-NOW, hub page, OTA device side | T01, T04, T06, T07, T14 |
| 2 | TinyML data tool + model, gateway, CoreIOT dashboard/RuleChain/alarms | T05, T08–T13, T15 |

AI tools were used to help write this code; see the report appendix.
