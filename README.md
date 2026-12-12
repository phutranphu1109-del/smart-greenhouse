# Smart Greenhouse – HCMUT IoT Course Project (Semester 261)

An indoor greenhouse with 2 pots that waters, cools and lights itself, built on **CoreIOT** with the
**IoT Gateway model**. A TinyML model on the hub predicts when each pot needs water.

Full design: [docs/PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md) · Repo layout:
[docs/Project_File_Tree.md](docs/Project_File_Tree.md) · How each part was built and tested:
[docs/progress/](docs/progress/README.md) · Evidence per T-code: [docs/evidence/](docs/evidence/) ·
Demo video scripts: [docs/video_scripts/](docs/video_scripts/)

> This README is **report Chapter 6 – Source Code User Guide**.

```
[Soil node: Pot B] --ESP-NOW--> [Hub: Pot A probe, light sensor, LCD, TinyML, web page]
                                         | MQTT
[Tasmota board: fan, grow LEDs,  <--MQTT--> [Gateway laptop: Mosquitto, Python bridge, <--MQTT--> [CoreIOT]
 light sensor, DHT20, rules]                 Flask page, forecast, SQLite history]       dashboard, rule chain,
                                                                                         alarms + Telegram, OTA
```

## 0. Hardware we actually used

The original plan was 3 YoloUNO boards plus a Tasmota 4-relay board. The lab only had **OhStem Yolo:Bit
kits**, borrowed for a day at a time, so the project runs on those. Anything we didn't have is
**simulated** by [tools/simulator.py](tools/simulator.py), which sends exactly the same MQTT messages as
the real device.

| Role | Board | Plugged in | Firmware env |
| --- | --- | --- | --- |
| **Hub** (Pot A) | Yolo:Bit **v5 rev B** (ESP32-S3) | P1 soil probe, P0 light sensor, P2 fan, P19.P20 LCD1602, 25 RGB LEDs on board | `firmware/hub`, env `yolo_bit` |
| **Soil node** (Pot B) | Yolo:Bit **v1** (classic ESP32 + CH340 USB) | P1 soil probe | `firmware/soil_node`, env `yolo_bit_classic` |
| **Tasmota board** (T01) | the same v5 board, reflashed with Tasmota for the T01 test | P0 light sensor, P2 fan, P19.P20 DHT20, on-board LEDs | [firmware/relay_board_tasmota/yolo_bit_setup.txt](firmware/relay_board_tasmota/yolo_bit_setup.txt) |
| Simulated | – | pump, mister, water tank (float switch), climate sensor when the DHT20 isn't plugged in | `tools/simulator.py` |

Pins per board are in [firmware/common/include/board_pins.h](firmware/common/include/board_pins.h). The
YoloUNO envs (`yolo_uno`) are still there and build, for the original 3-board plan.

## 1. Environment

| Part | Needs |
| --- | --- |
| Firmware | VS Code + PlatformIO (Core 6.x). Platform pinned to `espressif32@^6.9.0` (Arduino core 2.0.x), because `TensorFlowLite_ESP32@1.0.0` doesn't build on core 3.x |
| Gateway | Python **3.12**, Mosquitto 2.x, on a laptop or Raspberry Pi on the same Wi-Fi as the boards |
| AI tool | Python 3.12, TensorFlow 2.x, Streamlit |
| Cloud | a CoreIOT account (ThingsBoard PE), or the local ThingsBoard CE in `bonus/thingsboard-local` |
| Tasmota | Tasmota 32 S3 (`tasmota32s3.factory.bin`, 16.0.0 tested) |

**Wi-Fi:** the boards only use **2.4 GHz**. We used a phone hotspot on channel 6. The laptop must be on the
same network as the boards: if Windows switches the laptop to another Wi-Fi, the boards can't reach the
broker.

## 2. Install

```bash
git clone https://github.com/phutranphu1109-del/smart-greenhouse.git
cd smart-greenhouse
py -3.12 -m venv .venv && .venv\Scripts\activate     # Linux/macOS: python3.12 -m venv .venv && source .venv/bin/activate
pip install -r gateway/requirements.txt -r ai/requirements.txt
```

**Mosquitto** (local broker): on Windows `winget install EclipseFoundation.Mosquitto` (as admin) or the
installer from mosquitto.org; on a Pi/Linux `sudo apt install mosquitto mosquitto-clients`. Run it with our
config, which opens port 1883 on the LAN (Mosquitto 2 only listens on localhost by default):

```bash
mosquitto -c gateway/mosquitto.conf -v
```

No Mosquitto? `pip install amqtt` and `amqtt -c tools/test_broker.yaml` works for testing.

## 3. Configuration

Copy each example file and fill it in. The real files are gitignored: never commit them.

| Copy | To | What to set |
| --- | --- | --- |
| `firmware/hub/include/config.example.h` | `config.h` | Wi-Fi, `ESPNOW_CHANNEL`, `MQTT_HOST` = gateway laptop IP, CoreIOT host + **Hub Node token**, `USE_LOCAL_ACTUATORS` (1 = the hub's own fan and LEDs answer as relays 2 + 3) |
| `firmware/soil_node/include/config.example.h` | `config.h` | `NODE_ID` (1 = Pot A, 2 = Pot B), `ESPNOW_CHANNEL`, `HUB_MAC` (printed by the hub on boot), dry/wet calibration, Wi-Fi, CoreIOT host + **Soil Node token** |
| `gateway/config.example.yaml` | `gateway/config.yaml` | `coreiot.host` + **gateway token**, local broker host |
| `.env.example` | `.env` | Telegram bot, CoreIOT login for the measurement tools, N07 database password |

The firmware build copies `config.example.h` to `config.h` if it is missing, so `pio run` always compiles.

**ESP-NOW channel:** ESP-NOW and Wi-Fi share the radio, so every board must be on the Wi-Fi channel of
the hotspot or router. Set the same `ESPNOW_CHANNEL` on all boards; they print a warning on boot if it
differs.

**CoreIOT** (details in [coreiot/README.md](coreiot/README.md)):
1. Create device `Greenhouse Gateway` with **Is gateway** ticked and put its token in `gateway/config.yaml`.
   The child devices Pot A, Pot B, Climate, Relays and Hub are created by the gateway itself.
2. Create direct devices `Soil Node A`, `Soil Node B` (profile `Soil Node`) and `Hub Node` (profile
   `Hub Node`), and put their tokens in the firmware `config.h` files. They are used for OTA only.
3. Import the rule chain and dashboard, and set up alarms and OTA packages: follow `coreiot/README.md`.

## 4. Build and flash

```bash
cd firmware/hub       && pio run -e yolo_bit -t upload       # hub on the Yolo:Bit v5
cd firmware/hub       && pio run -e yolo_bit -t uploadfs     # hub web page (data/) -> LittleFS
cd firmware/soil_node && pio run -e yolo_bit_classic -t upload   # soil node on the Yolo:Bit v1
cd firmware/soil_node && pio run -e yolo_bit -t upload           # soil node on an ESP32-S3 Yolo:Bit
pio run                                                          # in either folder: compile all envs, no board needed
```

**A Yolo:Bit straight from the kit** runs OhStem's MicroPython and may refuse the first upload. Hold
**A**, press **RESET**, release A, then upload again. After our firmware is on it, uploads work normally.

**Serial monitor on the v1 board:** use `pio device monitor -b 115200 --dtr 0 --rts 0`. Otherwise
the monitor holds the board in download mode ("waiting for download").

**New TinyML model:** see section 7. The exporter writes `firmware/hub/include/model.h`; rebuild the hub.

**OTA image (T14):** bump `FW_VERSION` in the env in `platformio.ini` (101 = 1.0.1, 102 = 1.0.2),
run `pio run -e <env>`, and upload `.pio/build/<env>/firmware.bin` to CoreIOT as a package for the
`Soil Node` profile. Then assign it to the device (`coreiot/README.md` §5). The `.bin` must be built for the
same chip as the board: a `yolo_bit_classic` image for the v1, a `yolo_bit` image for an S3 board.

**Tasmota (T01):** flash `tasmota32s3.factory.bin` at address 0x0 (https://tasmota.github.io/install/ or
esptool). Then paste the blocks from
[firmware/relay_board_tasmota/yolo_bit_setup.txt](firmware/relay_board_tasmota/yolo_bit_setup.txt) into
Tools → Console:
- the pins (fan = Power2, LEDs = Power3, so the gateway mapping stays the same);
- the light sensor scale (`AdcParam1`) and `Pixels 25`, sent **after** the restart;
- Wi-Fi and MQTT with topic `greenhouse`;
- Rule2, the grow light: on below 200 between 06:00 and 18:00, off above 300.

The stock Tasmota build has no DHT20 (AHT2x) driver, so the fan rule (on above 32 °C, off below 30 °C, a
manual OFF sticks) runs in the Berry script
[aht20_fan.be](firmware/relay_board_tasmota/aht20_fan.be). Upload it in Tools → Manage File System as
`autoexec.be` and restart. The original 4-relay setup is in `setup_commands.txt` and `rules.txt`.

## 5. Power-on order

1. Hotspot or router (2.4 GHz), then join the gateway laptop to it.
2. Broker: `mosquitto -c gateway/mosquitto.conf`
3. Gateway: `python -m gateway.main` (from the repo root)
4. Simulator for the parts you don't have (section 6)
5. Tasmota board
6. Hub
7. Soil node

## 6. Verify

| Step | You should see |
| --- | --- |
| Gateway | `connected to local broker`, `connected to CoreIOT …`; the page at http://localhost:5000 shows "CoreIOT connected" |
| Hub serial | `[wifi] … channel 6`, `[espnow] listening, hub MAC …`, `[ml] model 3544 bytes…`; every 60 s `[ml] pot A: … -> ok (0.97) … us` |
| Soil node serial | `Soil node 2, fw_version 102 (1.0.2)`; every 10 s `[soil] raw … -> … %, seq 12 sent` |
| ESP-NOW | hub serial `[espnow] pot B … seq 12, lost 0` |
| Hub page | http://greenhouse.local or the hub's IP: pots, predictions, light, buttons |
| Tasmota | its web page (board IP); `mosquitto_sub -t "tele/greenhouse/#" -v` shows SENSOR every 10 s; covering the light sensor switches the LEDs on |
| CoreIOT | child devices under the gateway, live dashboard, the switches move the relays |
| Tests | `python -m pytest gateway/tests` → all pass |

### Simulator: with or without hardware

```bash
mosquitto -c gateway/mosquitto.conf          # terminal 1
python tools/simulator.py --speed 1          # terminal 2: fakes the hub, both pots, climate and all 4 relays
python -m gateway.main                       # terminal 3: gateway page http://localhost:5000
python tools/hub_page_preview.py             # optional: the hub page on http://localhost:8080
```

With real boards online, tell the simulator to leave those parts alone:
- `--real-hub`: the hub is online (don't fake Pot A, the hub status or the light);
- `--real-pot-b`: a real soil node 2 is online;
- `--real-relays 2,3`: the fan and LEDs are real;
- `--host <laptop IP>`: when the broker listens on the LAN address.

Simulator controls (`mosquitto_pub -h <broker> -t <topic> -m <value>`):

| Topic | Value | Effect |
| --- | --- | --- |
| `sim/greenhouse/heat` | `on` / `off` | temperature about 40 °C → high-temperature alarm + Telegram; back to about 31 °C → alarm cleared |
| `sim/greenhouse/dry` | `A` or `B` | that pot dries fast → AI "water now" → the rule chain runs the pump for 5 s |
| `sim/greenhouse/wet` | `A` or `B` | that pot is watered |
| `sim/greenhouse/tank` | `empty` / `full` | tank alarm; the rule chain blocks watering |

Test without a CoreIOT account: run a second broker on port 1884 (`tools/test_broker.yaml`), set
`coreiot: {host: localhost, port: 1884}`, and watch with `python tools/fake_coreiot.py`.

### Measurements (report Chapter 4)

`python tools/packet_loss.py --minutes 60 --label "2 m"` and
`python tools/measure_latency.py local-rpc|rpc|sensor|alarm`. See
[docs/progress/phase9_measurement_tools.md](docs/progress/phase9_measurement_tools.md).

## 7. AI data tool and training data (T05)

```bash
streamlit run ai/data_tool/app.py            # http://localhost:8501: 1 Record, 2 Label, 3 Train, 4 Export
```

The training data is **not in the repo** (`ai/data/` is gitignored). To build the same dataset we used:

1. **Public dataset:** download `Edge_IoT_Predictive_Irrigation_Dataset.xlsx` from Mendeley Data,
   doi:10.17632/jtsyb593fy.1 (CC BY 4.0), and convert it to our format:
   `python -m ai.data_tool.import_public <file.xlsx> ai/data/public_mendeley.csv`
2. **Synthetic data:** button "Generate 7 days of synthetic data" in tab 1, or `python -m ai.data_tool.synth_data`.
3. **Own readings:** tab 1 "Start recording" logs live MQTT data from the hub and the simulator.

Put the files together into one raw CSV, then use tab 2 (Label), tab 3 (Train) and tab 4 (Export). The
exporter writes `firmware/hub/include/model.h` and the normalisation constants the hub uses. With our
data (about 48,000 rows) training takes about 3 minutes and reaches about 87 % test accuracy (see
`docs/evidence/T05_*`).

## Demo video

Link: _add the YouTube or Google Drive link here_. Chapter timestamps per T-code are in the report.

## Team

2 members. The split below is a suggestion; edit it to match the task assignment table.

| Member | Part | Elements |
| --- | --- | --- |
| 1 | Tasmota board, soil node, hub firmware, ESP-NOW, hub page, OTA device side | T01, T04, T06, T07, T14 |
| 2 | TinyML data tool and model, gateway, CoreIOT dashboard, rule chain, alarms | T05, T08–T13, T15 |

AI tools were used to help write this code; see the report appendix.
