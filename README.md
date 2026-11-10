# Smart Greenhouse – HCMUT IoT Course Project (Semester 261)

An indoor greenhouse (2 pots) that waters, cools and lights itself, built on **CoreIOT** with
the **IoT Gateway model**. A TinyML model on the hub predicts when each pot needs water.

Full design: [docs/PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md) · Repo layout: [docs/Project_File_Tree.md](docs/Project_File_Tree.md)

> This README follows **report Chapter 6 – Source Code User Guide**. Sections marked *TODO* are
> filled in as each build phase is finished.

## 1. Environment

| Part | Needs |
| --- | --- |
| Firmware (soil nodes, hub) | VS Code + PlatformIO, 3× YoloUNO ESP32-S3 |
| Relay board | Tasmota on the lab ESP32 4-relay board, SHT30 + BH1750 (I2C) |
| Gateway | Python 3.11, Mosquitto, laptop or Raspberry Pi |
| AI tool | Python 3.11, TensorFlow, Streamlit |
| Cloud | a CoreIOT account (ThingsBoard-based) |

Board: `boards/yolo_uno.json` is the YoloUNO definition from the course sample project
(ESP32-S3, 8 MB flash), so the env is `yolo_uno`. If it ever fails, change `board` to
`esp32-s3-devkitc-1`.

## 2. Install

```bash
git clone <repo-url> smart-greenhouse
cd smart-greenhouse
python -m venv .venv && .venv\Scripts\activate      # Linux/macOS: source .venv/bin/activate
pip install -r gateway/requirements.txt
pip install -r ai/requirements.txt
```

Mosquitto (local broker): *TODO (phase 2)*

## 3. Configuration

Copy each example file and fill it in. The real files are gitignored – never commit them.

| Copy | To | What to set |
| --- | --- | --- |
| `firmware/soil_node/include/config.example.h` | `config.h` | `NODE_ID`, Wi-Fi channel, hub MAC, calibration, CoreIOT device token |
| `firmware/hub/include/config.example.h` | `config.h` | Wi-Fi SSID/password, channel, gateway IP |
| `gateway/config.example.yaml` | `config.yaml` | CoreIOT host + gateway token, local MQTT |
| `.env.example` | `.env` | Telegram bot (alerts), N07 password |

**Wi-Fi channel:** ESP-NOW and Wi-Fi share the radio, so pin the router to one channel and use
the same `ESPNOW_CHANNEL` on all boards.

**CoreIOT tokens:** *TODO (phase 4)* – create the gateway device, copy its access token.

## 4. Build and flash

```bash
cd firmware/soil_node && pio run                 # compile (no board needed)
cd firmware/soil_node && pio run -t upload       # flash
cd firmware/hub       && pio run -t upload
cd firmware/hub       && pio run -t uploadfs     # web page in data/ -> LittleFS
```

Tasmota: *TODO (phase 8)*

## 5. Power-on order

1. Router (fixed channel) and the gateway laptop/Pi with Mosquitto
2. `python gateway/main.py` *TODO (phase 2)*
3. Relay board (Tasmota)
4. Hub
5. Soil nodes

## 6. Verify

*TODO* – what each step should show (serial logs, gateway log, CoreIOT dashboard, hub page).

### Without hardware

`python tools/simulator.py` fakes the soil nodes, hub and Tasmota over MQTT. *TODO (phase 2)*

## Team

| Member | Part | Elements |
| --- | --- | --- |
| 1 | Relay board + Tasmota | T01 |
| 2 | Soil nodes + hub + ESP-NOW + hub page | T06, T07, T04/T14 device side |
| 3 | TinyML data tool + model | T04, T05 |
| 4 | Gateway + CoreIOT + OTA | T08–T15 |

AI tools were used to help write this code; see the report appendix.
