# Relay board – Tasmota (F02, F04, F05, F06 / T01)

The lab ESP32 4-relay board runs stock Tasmota: SHT30 + BH1750 on I2C (T01), 4 relays, local rules.

| File | What |
| --- | --- |
| `template.json` | GPIO template: Switch1 (float switch) on input 1, I2C SDA/SCL, relays 1–4 |
| `setup_commands.txt` | console commands: template, MQTT host + topic `greenhouse`, TelePeriod, time zone, safety options, enable rules |
| `rules.txt` | Rule1 fan 32/30 °C + fast > 35 °C alert, Rule2 grow light < 200 lux 06:00–18:00, Rule3 float-switch tank lock |

Relays: **R1 pump, R2 fan, R3 grow light, R4 mister** → `cmnd/greenhouse/Power1..4`.

## Steps

1. Flash Tasmota with the web installer (https://tasmota.github.io/install/): `Tasmota32` for an
   ESP32, `Tasmota32C3` for an ESP32-C3. Join its AP, give it the greenhouse Wi-Fi.
2. Wire SHT30 + BH1750 in parallel on the same I2C bus (3V3, GND, SDA, SCL) – the UEXT header
   carries I2C on the QSZNTEC board.
3. Paste `setup_commands.txt` blocks 1–3 into **Console**, then the 3 rules from `rules.txt`,
   then block 4. Check with `Status 8` / `I2CScan` (block 5).
4. Verify from the gateway: `mosquitto_sub -h localhost -t "tele/greenhouse/#" -t "stat/greenhouse/#" -v`
   should show `{"SHT3X":{"Temperature":…,"Humidity":…},"BH1750":{"Illuminance":…}}` every 30 s.

## Safety built in

- `PulseTime1 100`: the pump relay switches itself off after 10 s (backs up the gateway timer).
- `PowerOnState 0`: everything off after a reboot.
- Rule3 turns the pump off when the tank is empty, even with no network.
- `SetOption114 1`: the float switch only reports, it never toggles a relay.

> TODO(verify on hardware): the lab board in the TA photo is a purple QSZNTEC board, maybe not the
> YD-ESP32-C3-4IN4OUT the template came from. Check its chip and pins (relays on GPIO 4–7?,
> inputs on 0/1/8/9?, free pins for I2C), its supply voltage and relay rating before wiring the
> pump/fan.

Evidence for T01: console screenshot with SHT3X/BH1750 values, the rule text, the fan clicking
when you warm the sensor, MQTT messages on the gateway (`docs/evidence/T01_*.png`).
