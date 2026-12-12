# Progress notes – start here in a new session

One note per build phase (CLAUDE.md build order). Each says what's in it, how it works, what was
tested, and what is still open. Last update: 2026-11-11.

| Phase | Note | Status |
| --- | --- | --- |
| 1 Scaffold | (README, .gitignore, example configs) | done, committed (first commit) |
| 2 Simulator + gateway bridge (T08, T15) | [phase2_simulator_gateway.md](phase2_simulator_gateway.md) | done, tested end to end with simulator + fake CoreIOT |
| 3 Gateway extras (T09, T10) | [phase3_gateway_extras.md](phase3_gateway_extras.md) | done, tested with simulator |
| 4 CoreIOT (T11–T15) | [phase4_coreiot.md](phase4_coreiot.md) | **live on CoreIOT** (2026-11-11), tested with simulator; Telegram + OTA packages open |
| 5 AI pipeline (T05) | [phase5_ai_pipeline.md](phase5_ai_pipeline.md) | done on synthetic data (96.9 %, 3.5 KB) |
| 6 Hub firmware (T04, T06, T07) | [phase6_hub_firmware.md](phase6_hub_firmware.md) | compiles, not run on a board |
| 7 Soil node + OTA (T06, T14) | [phase7_soil_node_ota.md](phase7_soil_node_ota.md) | compiles, OTA not tested |
| 8 Tasmota (T01) | [phase8_tasmota.md](phase8_tasmota.md) | written, not tested on the board |
| 9 Measurement tools | [phase9_measurement_tools.md](phase9_measurement_tools.md) | local modes tested with simulator |
| 10 Bonus N07 | [phase10_bonus_thingsboard.md](phase10_bonus_thingsboard.md) | written, Docker not installed |

## Decisions made with the user (2026-11-10)

- Soil nodes join Wi-Fi + CoreIOT **only for OTA**; soil data stays on ESP-NOW.
- OTA on **soil nodes and hub** (shared `firmware/common/src/ota_client.cpp`); hub OTA ships the
  retrained `model.h`.
- Python **3.12** (`.venv`); 3.11 not installed, TensorFlow has no 3.14 support.
- Group of **2**: build all 13 elements + N07, skip N06.
- Claude **does not commit**; each member commits their own parts from their own account.

## Environment on this PC

- `.venv` (Python 3.12) has everything from `gateway/requirements.txt` + `ai/requirements.txt`
  (+ `amqtt` for a test broker).
- PlatformIO: `~/.platformio/penv/Scripts/pio.exe` (not on PATH).
- Mosquitto 2.1.2: installed 2026-11-11 (winget), runs as Windows service `mosquitto`, localhost:1883 only
  (default config). `C:\Program Files\mosquitto` is not on PATH.
- GitHub CLI: `C:\Program Files\GitHub CLI\gh.exe`, logged in as phutranphu1109-del.

## Open items (need hardware, an account, or a person)

- [x] CoreIOT: gateway device + tokens, rule chain, dashboard, alarms; JSON in `coreiot/` (2026-11-11)
- [x] CoreIOT: Telegram alerts working (2026-11-11)
- [ ] CoreIOT: OTA packages (need a flashed board)
- [ ] Real data collection (5–7 days) → retrain → report the real accuracy/confusion matrix
- [ ] Hardware TODOs: soil ADC pin + calibration, relay board model/pins/voltage, float switch
      polarity, LED lux (Rule2), router channel
- [ ] Evidence screenshots in `docs/evidence/` per T-code
- [ ] Ch. 4 measurements on the real system
