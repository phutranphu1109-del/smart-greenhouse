# Project file tree

> The original `plans/Project_File_Tree.md` was not available when the repo was scaffolded,
> so this tree was rebuilt from CLAUDE.md and PROJECT_CONTEXT.md. If the original differs,
> the original wins: replace this file and move folders to match.

Files marked *(phase N)* don't exist yet; they're added in that build phase.

```
smart-greenhouse/
├── CLAUDE.md                       instructions for Claude Code
├── README.md                       = report Chapter 6
├── .gitignore
├── .env.example                    Telegram + N07 secrets template
│
├── docs/
│   ├── PROJECT_CONTEXT.md          features F01–F09, T-codes, decisions
│   ├── Project_File_Tree.md        this file
│   └── evidence/                   screenshots/logs named by T-code (T14_ota_v1_to_v2.png)
│
├── firmware/
│   ├── common/include/
│   │   └── greenhouse_packet.h     ESP-NOW packet struct (T06)
│   ├── soil_node/                  F01, F08 – T06, T14
│   │   ├── platformio.ini
│   │   ├── boards/yolo_uno.json
│   │   ├── include/config.example.h
│   │   └── src/
│   │       ├── main.cpp
│   │       ├── soil_sensor.cpp     ADC averaging + calibration      (phase 7)
│   │       ├── espnow_sender.cpp   send with sequence number        (phase 7)
│   │       └── ota_client.cpp      CoreIOT OTA                       (phase 7)
│   ├── hub/                        F03, F07 – T04, T06, T07
│   │   ├── platformio.ini
│   │   ├── boards/yolo_uno.json
│   │   ├── include/
│   │   │   ├── config.example.h
│   │   │   └── model.h             int8 TFLite model                 (phase 5)
│   │   ├── src/
│   │   │   ├── main.cpp
│   │   │   ├── espnow_receiver.cpp 30-min buffer                     (phase 6)
│   │   │   ├── feature_builder.cpp 6 normalised inputs               (phase 6)
│   │   │   ├── inference.cpp       TFLite                            (phase 6)
│   │   │   ├── mqtt_link.cpp       publish + commands                (phase 6)
│   │   │   └── web_server.cpp      ESPAsyncWebServer                 (phase 6)
│   │   └── data/index.html         LittleFS page                     (phase 6)
│   └── relay_board_tasmota/        F02, F05, F06 – T01
│       ├── README.md
│       ├── template.json                                             (phase 8)
│       ├── setup_commands.txt                                        (phase 8)
│       └── rules.txt                                                 (phase 8)
│
├── gateway/                        F04, F07, F09 – T08, T09, T10, T15
│   ├── config.example.yaml
│   ├── requirements.txt
│   ├── main.py                     starts bridge + forecast + web    (phase 2)
│   ├── bridge/
│   │   ├── local_mqtt.py           hub + Tasmota side                (phase 2)
│   │   ├── coreiot_gateway.py      v1/gateway/* API                  (phase 2)
│   │   └── tasmota_mapper.py       RPC -> cmnd/greenhouse/PowerN     (phase 2)
│   ├── storage/history.py          SQLite                            (phase 3)
│   ├── ai/forecast.py              hours until 30 % (T09)            (phase 3)
│   ├── web/                        Flask page (T10)                  (phase 3)
│   │   ├── app.py
│   │   ├── templates/
│   │   └── static/
│   └── tests/test_tasmota_mapper.py                                  (phase 2)
│
├── ai/                             F03 – T05
│   ├── requirements.txt
│   ├── data/                       raw logs (gitignored except samples)
│   ├── models/                     training output (gitignored)
│   └── data_tool/                                                    (phase 5)
│       ├── app.py                  Streamlit: record/label/train/export
│       ├── collector.py
│       ├── labeler.py              look-ahead labels
│       ├── trainer.py              Keras, accuracy + confusion matrix
│       ├── exporter.py             int8 -> firmware/hub/include/model.h
│       └── synth_data.py           synthetic dataset
│
├── coreiot/                        T11, T12, T13
│   ├── README.md
│   ├── dashboards/                                                   (phase 4)
│   ├── rulechains/                                                   (phase 4)
│   └── device_profiles/                                              (phase 4)
│
├── tools/
│   ├── simulator.py                fake soil/hub/Tasmota MQTT        (phase 2)
│   ├── measure_latency.py          Chapter 4                         (phase 9)
│   └── packet_loss.py              Chapter 4                         (phase 9)
│
└── bonus/thingsboard-local/        N07
    └── docker-compose.yml                                            (phase 10)
```
