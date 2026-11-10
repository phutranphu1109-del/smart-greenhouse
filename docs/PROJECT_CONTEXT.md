# Smart Greenhouse – IoT Course Project Context

Summary of the planning conversation (29 Oct – 10 Nov 2026). Everything decided so far is here, so a new session (or Claude Code) can continue without re-asking.

## 1. Course and grading

- Course: Internet of Things, HCMUT, Semester 261 (2026–2027), lecturer Dr. Nguyễn Hòa Hưng; TA Lê Trọng Nhân.
- Required platform: **CoreIOT** server (ThingsBoard-based) + **ESP32-S3 YoloUNO** board. Multiple devices working together, using the direct model, the IoT Gateway model or both.
- Deliverables (due Week 16, via LMS):
  - PDF report following the template, named `[ClassCode]_[GroupCode]_IoTReport.pdf`, including the Technology Self-Assessment table and the Task Assignment table
  - public GitHub repo with README.md; the commit history must show each member's work
  - 5–10 min demo video showing every claimed element
- Score = min(8, Σ technology T01–T15) + report (≤ 2) + min(1, Σ advanced N01–N07). An element scores **only with evidence** (screenshots, logs, video timestamps, code links).
- The T/N elements are a **menu, not mandatory**: pick enough to reach the cap.
- **4-member groups** (the maximum): every part is scaled ×1.33 (tech cap ≈ 10.64, report ≈ 2.66, creativity ≈ 1.33), then rescaled to 10. That means about a third more scope.
- Point values follow the report template: T01 0.5, T02 1.0, T03 1.5, T04 1.0, T05 1.0, T06 1.5, T07 1.0, T08 1.0, T09 1.0, T10 1.0, T11 1.0, T12 1.0, T13 0.5, T14 2.0, T15 2.0. (The announcement swaps T05/T06; ask the lecturer.)
- AI tool use must be declared in the report appendix.

### Lecturer hints

- TinyML: use the Arduino library **TensorFlowLite_ESP32 @ 1.0.0** (tanakamasayuki), and build a tool similar to **https://data2model.pages.dev/** (collect → label → train → export). Together these cover T04 and T05.
- Lab relay board: ESP32 4-relay board (template page: YD-ESP32-C3-4IN4OUT, relays on GPIO 4–7, inputs on GPIO 0/1/8/9, Tasmota template below). Flash Tasmota and switch relays from sensor rules, or program it in C/C++.
  `{"NAME":"YD-ESP32-C3-4IN4OUT","GPIO":[32,33,0,0,224,225,226,227,34,35,0,0,0,0,0,0,0,0,0,0,0,0],"FLAG":0,"BASE":1}`
  The board in the TA's photo is a purple **QSZNTEC** ESP32 board with UEXT headers and inputs rated up to 30 VDC. **Check its chip and pins before using that template.**
- Lab kits sit outside rooms **301B9** and **812H6**: 5 YoloUNO kits (Grove shield + a temperature/humidity sensor) and 2 ESP32 4-relay boards each. Borrow them with your student card and **return them the same day**.

## 2. Chosen topic: Smart Greenhouse

A small indoor greenhouse (box with 2 pots) that waters, cools and lights itself. A TinyML model on the hub **predicts** when each pot will need water, from soil, temperature, humidity and light together.

### Features

| Code | Feature | Device |
| --- | --- | --- |
| F01 | Soil moisture in 2 pots every 10 s, sent to the hub over ESP-NOW | Soil nodes |
| F02 | Air temperature, humidity and light every 30 s through Tasmota | Relay board |
| F03 | Predict each pot's state (OK / water soon / water now / overwatered) every 60 s | Hub (TinyML) |
| F04 | Auto-watering: pump 5 s when "water now", max once per 30 min | RuleChain + relay |
| F05 | Fan on > 32 °C, off < 30 °C; alert > 35 °C within 10 s | Tasmota rule + CoreIOT |
| F06 | Grow light on when < 200 lux, 06:00–18:00 | Tasmota rule |
| F07 | Monitor and control on 3 interfaces: CoreIOT dashboard, gateway page, hub page | All |
| F08 | OTA firmware and model update for soil nodes | Soil nodes |
| F09 | Gateway forecasts hours until each pot needs water, every 10 min | Gateway |

### Feature → technology element mapping (report Table 2.1)

| Feature | Elements |
| --- | --- |
| F01 | T06 |
| F02 | T01 |
| F03 | T04, T05 |
| F04 | T12, T08 |
| F05 | T01, T12, T13 |
| F06 | T01 |
| F07 | T07, T08, T10, T11, T15 |
| F08 | T14 |
| F09 | T09 |

Total: 13/15 elements, 14.5 raw points. T02 (RS485) and T03 (BLE) are unused spares. Bonus: N07 (self-hosted ThingsBoard in Docker), plus N06 (custom event-logging dashboard) for a 4-person group.

### Architecture (IoT Gateway model)

```
[Soil node A] [Soil node B]   YoloUNO + capacitive soil sensor
        \       /
       ESP-NOW (T06)
           |
     [Hub - YoloUNO]   TinyML (T04) + local web page (T07)
           |  Wi-Fi / MQTT
 [Gateway - laptop/Pi]  Mosquitto + Python bridge, Flask UI (T10), trend AI (T09)
      |                         \
 Wi-Fi/MQTT                 ThingsBoard gateway MQTT API (T08, T15)
      |                           \
 [Relay board, Tasmota]          [CoreIOT] dashboard T11, RuleChain T12,
  SHT30 + BH1750 I2C (T01)        alarms T13, OTA T14
  R1 pump, R2 fan, R3 light, R4 mister
```

- Telemetry going up: soil node → ESP-NOW → hub (adds the prediction) → local MQTT → gateway → CoreIOT child devices (Pot A, Pot B, Climate, Relays).
- Commands coming down: dashboard or RuleChain RPC → gateway → Tasmota command (e.g. `cmnd/greenhouse/Power1 ON`).
- Offline: Tasmota rules keep switching the fan and light without the internet.
- ESP-NOW and Wi-Fi must use the **same channel**, so pin the router channel.

### TinyML design

- Inputs (per pot per minute): moisture %, moisture change over 30 min (%/h), temperature, humidity, light (scaled), minutes since last watering.
- Labels are computed afterwards with a look-ahead, so the model really predicts and doesn't just copy a threshold:
  - water now: < 30 %
  - water soon: will drop below 30 % within 3 h
  - OK: stays above 30 % for 3 h
  - overwatered: > 85 %
- Model: Dense 16 → 8 → 4 softmax, int8 quantized, exported as `model.h`. Targets: accuracy > 85 %, < 20 KB, < 5 ms inference. Report the confusion matrix.
- Data: log every minute for 5–7 days, about 10k rows. Lab boards go back every evening, so log on a **personally owned ESP32**.
- Data tool (T05): a Streamlit app with record / label / train / export steps.

### CoreIOT

- One gateway device with child devices; a device profile per type; a dashboard from a template with charts, gauges, 4 relay switches, a watering history and alarms.
- RuleChain:
  - "water now" and last watering > 30 min ago → RPC pump on, wait 5 s, pump off, save `lastWatered`
  - "water soon" → notice only
  - temperature > 35 → alarm
  - tank empty → alarm and block the pump
- Alerts via email or Telegram. OTA: upload `soil_node_vX.bin` and assign it to the soil-node profile; v1.1 carries the retrained model.

### Hardware

- Borrow from the lab: 3 YoloUNO (2 soil nodes + hub), 1 ESP32 4-relay board, the Grove temperature/humidity sensor.
- Buy (about 500–600k ₫ total):
  - 2 capacitive soil sensors v1.2
  - SHT30 (I2C) and BH1750 (I2C)
  - 5 V pump + tube, fan, LED strip, 5 V mister
  - float switch (optional)
  - power supply matched to the relay board (check its input rating first)
  - wires, box, pots, tank, tray
- Own: 1 cheap ESP32 + 1 soil sensor for home data logging; a laptop or Pi as the gateway.

### Measurements for Chapter 4

Repeat each 10–20 times and report mean, min and max:

- sensor → dashboard latency (< 3 s)
- button → relay (< 2 s)
- ESP-NOW packet loss at 2 m and 10 m (< 2 %)
- model accuracy (> 85 %), size and inference time
- alert latency (< 10 s)
- OTA time
- water per watering

### Team split (4 people; with 3, merge member 4 into members 2 and 3)

1. Relay board + Tasmota + wiring (T01)
2. Soil nodes + hub + ESP-NOW + hub web page (T06, T07, device side of T04 and T14)
3. TinyML data tool + model (T04, T05)
4. Gateway + CoreIOT + OTA (T08–T15)

### Open questions

- [ ] Group size (3 or 4)?
- [ ] Can a relay board be taken home, or only used in lab hours?
- [ ] T05/T06 point values: template or announcement?
- [ ] The exact relay board model and its supply voltage and relay rating
- [ ] Soil-node OTA: Wi-Fi only for OTA, or move OTA to the hub?

## 3. Related files (project shared folder `/mnt/project-files/`)

- `Project_Annoucement_IoT.pdf`, `IoTReport_Template.docx`: the official course documents
- `plans/Smart_Greenhouse_Design.docx`: the full design
- `plans/Anh_xa_tinh_nang_cong_nghe.docx`: the Vietnamese feature ↔ element mapping
- `plans/Plan_nhap_do_an_IoT.docx`: the Vietnamese rough plan of all 4 topics
- `plans/Project_File_Tree.md` / `.docx`: the repo layout
- `plans/CLAUDE.md`: instructions for Claude Code (copy it to the repo root)
