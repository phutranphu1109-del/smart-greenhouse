# Phase 8 – Tasmota relay board config (T01)

Status: **written** (2026-11-10). Can't be tested without the board; the simulator copies the
same rules (`tools/simulator.py → tasmota_rules`) so the rest of the system behaves the same.

## What's in it (`firmware/relay_board_tasmota/`)

- `template.json` – lab template with Button1 → **Switch1** (160, float switch) and GPIO2/3 →
  **I2C SDA (640) / SCL (608)**. Relays stay on GPIO 4–7 (224–227).
- `setup_commands.txt` – Backlog blocks: template + `Module 0`; MQTT host/port/topic `greenhouse`;
  `TelePeriod 30`, `Timezone 7`, `SetOption114 1`, `SwitchMode1 1`, `PulseTime1 100`,
  `PowerOnState 0`; enable rules; checks (`Status 8`, `I2CScan`).
- `rules.txt` – 3 rule sets (166 / 277 / 144 chars, limit 511).
- `README.md` – flashing + wiring + verify steps.

## The rules

| Rule | Logic | Feature |
| --- | --- | --- |
| Rule1 | `SHT3X#Temperature>32` → Power2 ON, `<30` → OFF; `>35` → `Publish greenhouse/climate/temperature %value%` | F05 |
| Rule2 | lux `<200` and 06:00–18:00 → Power3 ON; `>700` → OFF; 06:00 check with Var1 = last lux; 18:00 → OFF | F06 |
| Rule3 | `Switch1#State=0` → Power1 OFF + `Publish greenhouse/alarm tank_empty`; `=1` → `tank_ok` | F04 |

## Change made to other parts because of this phase

- **Fast > 35 °C alert (F05 "within 10 s"):** Tasmota only sends SENSOR every 30 s, so Rule1 also
  publishes `greenhouse/climate/temperature` the moment it crosses 35 °C. The gateway
  (`local_mqtt.py`) forwards it as Climate `temperature` telemetry → the RuleChain alarm fires at
  once. The simulator publishes the same topic when its temperature crosses 35 °C.

## Assumptions to check on the board (TODO(verify on hardware))

- Board chip/pins (QSZNTEC vs YD-ESP32-C3 template), free I2C pins, supply voltage, relay rating.
- Float switch polarity (State 0 = empty?).
- How much light the LED strip adds (Rule2 off-level 700 lux).
- IF statements need USE_EXPRESSION + SUPPORT_IF_STATEMENT; if `Rule2` errors, flash the full
  `tasmota32` build (not lite).
- Tasmota sensor-comparison triggers fire once per crossing (edge), so actions aren't repeated.
