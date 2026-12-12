# Phase 3 – Yolo:Bit bring-up and data logging (2026-11-16)

HANDOFF.md phase 3: the one real board we have reads its sensors, publishes them in the same
MQTT format as the simulator, and the collector starts logging real data for the TinyML model.

## What the board really is

| | HANDOFF.md said | Measured |
| --- | --- | --- |
| Board | Yolo:Bit, classic ESP32 | **Yolo:Bit v5 revB, ESP32-S3-WROOM-1** (esptool: ESP32-S3, 16 MB flash, 8 MB PSRAM, native USB `303a:1001`) |
| Pin map | OhStem's `variants/yolobit/pins_arduino.h` | That file is for the **old** classic-ESP32 Yolo:Bit and does not apply |

Because it is an ESP32-S3 like the YoloUNO, the hub firmware runs on it with the existing
`boards/yolo_uno.json`; only the pins differ.

## Pin map (measured with `tools/pin_finder`)

| Part | GPIO | Raw reading |
| --- | --- | --- |
| Light sensor | 1 | room ~3700, covered ~0 |
| Soil probe | 2 | dry air 0, gripped ~1000 |
| I2C SDA / SCL (P20 / P19) | 11 / 12 | LCD1602 at `0x21`, on-board accelerometer at `0x19` |

All pins are in `firmware/common/include/board_pins.h` (`BOARD_YOLO_BIT` / `BOARD_YOLO_UNO`).
Never use GPIO19/20 (USB) or 26–37 (flash + PSRAM).

Gotchas found on the way:
- The Yolo:Bit must be **pushed fully into the yellow edge slot** of the expansion board, or no
  port gets power or signals.
- At power-on some pin holds the I2C bus low. Setting every free pin to a plain input first
  frees it (`tools/yolobit_bringup`). Which pin it is: TODO(verify on hardware).

## Fan (added 2026-11-16)

The OhStem mini fan is in the third side port = **GPIO4** (found with `tools/output_finder`,
which switches each free pin on for 3 s and shows the number on the LCD).
`firmware/hub/src/actuators.cpp` makes the hub answer `cmnd/greenhouse/Power2` and reply
`stat/greenhouse/POWER2` exactly like Tasmota relay 2, so the dashboard Fan switch, the gateway
page and the rule chain work unchanged. Run the simulator with `--real-relays 2` so it stops
pretending to be the fan (add `--no-rules` to stop the "fan off below 30 °C" rule while testing).
Tested: gateway `setFan(true)` → board `[fan] ON` → gateway state fan = true, and back off.

## Grow light (added 2026-11-16)

The kit's WS2812 RGB LEDs on **GPIO45** (found with `tools/output_finder`, which now also sends
LED data) act as the grow light: relay 3 / the Light switch makes them glow purple (red + blue).
Run the simulator with `--real-relays 2,3`. Tested: gateway `setLight(true)` → board
`[grow light] ON` → gateway state light = true, and back off.

Automatic grow light (`AUTO_LIGHT`, `actuators_auto_light()`): the rules.txt rule now runs on the
hub with the **real** light sensor – day (06–18 h) and < 200 lux → ON, night or > 700 lux → OFF,
checked every 10 s, and it reports `stat/greenhouse/POWER3` so the dashboard follows. Tested
2026-11-16 13:20: covered sensor 10 lux → ON, uncovered 886 lux → OFF, twice.

## What changed

| File | Change |
| --- | --- |
| `firmware/common/include/board_pins.h` | new – all pins, per board |
| `firmware/hub/src/local_sensors.cpp` | new – soil probe → Pot A (same buffer as an ESP-NOW packet), light → `tele/greenhouse/SENSOR` as `BH1750` |
| `firmware/hub/src/espnow_receiver.cpp` | `pot_add_reading()` shared by ESP-NOW and the local sensors |
| `firmware/hub/platformio.ini` | envs `yolo_bit` (default, flashed) and `yolo_uno` (must compile) – both build |
| `firmware/hub/include/config.example.h` | `USE_LOCAL_SENSORS`, `USE_ESPNOW`, soil/light calibration |
| `tools/simulator.py` | `--real-hub`: don't fake Pot A, hub status or light |
| `ai/data_tool/collector.py` | merges partial SENSOR messages (board = light, simulator = temp/humidity) |
| `tools/pin_finder/`, `tools/yolobit_bringup/` | one-off bring-up sketches |

## How to run it

1. Laptop and board on the **same 2.4 GHz network** (a phone hotspot works; the cafe Wi-Fi put
   them on two different subnets). Put the SSID and the laptop IP (`MQTT_HOST`) in
   `firmware/hub/include/config.h`, then `cd firmware/hub && pio run -t upload`.
2. Mosquitto on the LAN (once, as admin): `Stop-Service mosquitto` and a firewall rule for TCP 1883.
   Then `mosquitto -c gateway/mosquitto.conf -v`.
3. `python -m gateway.main`
4. `python tools/simulator.py --real-hub --speed 1` – fakes only Pot B, temperature/humidity, relays.
5. `python -m ai.data_tool.collector ai/data/real_yolobit.csv`

## Verified (2026-11-16)

- Board serial: `[wifi] 172.20.10.3, channel 6`, `[local] soil raw 0 -> 0.0 %, light raw 3759 -> 940 lux`, `[ota] connected to CoreIOT as hub 1.0.0`.
- Mosquitto: `New client connected from 172.20.10.3 as greenhouse-hub`.
- Gateway `/api/state`: Pot A from the board with an **on-device prediction** (`water_soon`, 0.57),
  Pot B from the simulator, light 944 lux from the board, hub status `inference_us: 256`, CoreIOT connected.
- `ai/data/real_yolobit.csv` gets one row per pot per minute.

## Still open

- Soil calibrated 2026-11-16: air 0, tap water ~2000, freshly watered soil ~2900 → `SOIL_RAW_WET 2900`
  (the probe measures conductivity, so wet soil reads higher than water). Pot A read 88–95 % after.
- Rows in `ai/data/real_yolobit.csv` before ~12:21 on 2026-11-16 are probe-in-air / calibration
  junk – drop them before training.
- `LIGHT_LUX_PER_COUNT` is still a guess: compare with a phone lux-meter app.
- The two-prong probe is powered all the time, which corrodes it in wet soil; if Pot A drifts
  down while the soil looks unchanged, power the probe only while reading.
- DHT20, relay, pump and fan are not in hand yet: temperature/humidity and relays stay simulated.
