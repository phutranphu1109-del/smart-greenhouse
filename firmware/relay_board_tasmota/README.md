# Relay board – Tasmota (F02, F05, F06 / T01)

Filled in during phase 8:

- `template.json` – GPIO template for the lab 4-relay board
- `setup_commands.txt` – Backlog for I2C pins (SHT30 + BH1750), MQTT host, topic `greenhouse`
- `rules.txt` – fan on > 32 °C / off < 30 °C, grow light < 200 lux 06:00–18:00, float switch alarm

Relays: R1 pump, R2 fan, R3 light, R4 mister → `cmnd/greenhouse/Power1..4`.

> TODO(verify on hardware): the lab board in the TA photo is a purple QSZNTEC board.
> Check its chip and pins before using the YD-ESP32-C3-4IN4OUT template.
