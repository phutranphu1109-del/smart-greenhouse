# Project file tree

> The original `plans/Project_File_Tree.md` was not available when the repo was scaffolded,
> so this tree was rebuilt from CLAUDE.md and PROJECT_CONTEXT.md. If the original differs,
> the original wins: replace this file and move folders to match.

Updated 2026-11-10 after phases 2–10. *(added)* = not in the first plan, see the note per file.

```
smart-greenhouse/
├── CLAUDE.md                       instructions for Claude Code
├── README.md                       = report Chapter 6
├── .gitignore
├── .env.example                    Telegram, CoreIOT login (measurement tools), N07 secrets
│
├── docs/
│   ├── PROJECT_CONTEXT.md          features F01–F09, T-codes, decisions
│   ├── Project_File_Tree.md        this file
│   ├── progress/                   one note per build phase: what's in it + how it works (added)
│   └── evidence/                   screenshots/logs named by T-code (T14_ota_v1_to_v2.png)
│
├── firmware/
│   ├── common/                     shared PlatformIO library (lib_deps = symlink://../common)
│   │   ├── library.json            (added)
│   │   ├── include/
│   │   │   ├── greenhouse_packet.h ESP-NOW packet struct (T06)
│   │   │   └── ota_client.h        (added)
│   │   └── src/ota_client.cpp      CoreIOT OTA, used by soil nodes AND hub (moved here from soil_node/src)
│   ├── soil_node/                  F01, F08 – T06, T14
│   │   ├── platformio.ini
│   │   ├── boards/yolo_uno.json
│   │   ├── scripts/use_config.py   picks config.h or config.example.h (added)
│   │   ├── include/config.example.h, soil_node.h
│   │   └── src/
│   │       ├── main.cpp
│   │       ├── soil_sensor.cpp     ADC averaging + calibration
│   │       └── espnow_sender.cpp   send with sequence number
│   ├── hub/                        F03, F07, F08 – T04, T06, T07, T14
│   │   ├── platformio.ini
│   │   ├── boards/yolo_uno.json
│   │   ├── scripts/use_config.py   (added)
│   │   ├── include/
│   │   │   ├── config.example.h
│   │   │   ├── hub.h               shared state + module functions (added)
│   │   │   └── model.h             int8 TFLite model (generated)
│   │   ├── src/
│   │   │   ├── main.cpp
│   │   │   ├── espnow_receiver.cpp 30-min buffer
│   │   │   ├── feature_builder.cpp 6 inputs (normalised in inference.cpp)
│   │   │   ├── inference.cpp       TFLite
│   │   │   ├── mqtt_link.cpp       publish + commands
│   │   │   └── web_server.cpp      ESPAsyncWebServer
│   │   └── data/index.html         LittleFS page
│   └── relay_board_tasmota/        F02, F04, F05, F06 – T01
│       ├── README.md
│       ├── template.json
│       ├── setup_commands.txt
│       └── rules.txt
│
├── gateway/                        F04, F07, F09 – T08, T09, T10, T15
│   ├── config.example.yaml
│   ├── requirements.txt
│   ├── mosquitto.conf              LAN listener for the boards (added)
│   ├── main.py                     starts bridge + forecast + web
│   ├── bridge/
│   │   ├── local_mqtt.py           hub + Tasmota side
│   │   ├── coreiot_gateway.py      v1/gateway/* API
│   │   └── tasmota_mapper.py       RPC -> cmnd/greenhouse/PowerN
│   ├── storage/history.py          SQLite
│   ├── ai/forecast.py              hours until 30 % + event detection (T09)
│   ├── web/                        Flask page (T10)
│   │   ├── app.py
│   │   ├── templates/index.html
│   │   └── static/app.js, style.css
│   └── tests/test_tasmota_mapper.py, test_forecast.py
│
├── ai/                             F03 – T05
│   ├── requirements.txt
│   ├── data/                       raw logs (gitignored except samples)
│   ├── models/                     training output (gitignored)
│   └── data_tool/
│       ├── app.py                  Streamlit: record/label/train/export
│       ├── common.py               feature + label definitions (added)
│       ├── collector.py
│       ├── labeler.py              look-ahead labels
│       ├── trainer.py              Keras, accuracy + confusion matrix
│       ├── exporter.py             int8 -> firmware/hub/include/model.h
│       └── synth_data.py           synthetic dataset
│
├── coreiot/                        T11, T12, T13, T14, T15
│   ├── README.md                   manual setup steps (JSON schema version unknown)
│   ├── rulechains/scripts/*.js     script-node bodies to paste (added)
│   ├── dashboards/                 export from CoreIOT after building it
│   ├── rulechains/
│   └── device_profiles/
│
├── tools/
│   ├── simulator.py                fake soil/hub/Tasmota MQTT
│   ├── hub_page_preview.py         hub page on a PC, fed by MQTT
│   ├── fake_coreiot.py             stand-in CoreIOT for tests (added)
│   ├── test_broker.yaml            amqtt broker when Mosquitto is missing (added)
│   ├── measure_latency.py          Chapter 4
│   └── packet_loss.py              Chapter 4
│
└── bonus/thingsboard-local/        N07
    ├── docker-compose.yml
    └── README.md
```
