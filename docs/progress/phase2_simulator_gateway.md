# Phase 2 – Simulator + gateway bridge (T08, T15)

Status: **done, tested without hardware** (2026-11-10). 14 unit tests pass, end-to-end test passed
(simulator → local broker → gateway → fake CoreIOT, and RPCs back down).

## What's in it

| File | What it does |
| --- | --- |
| `gateway/bridge/tasmota_mapper.py` | Pure functions, no MQTT: RPC `setPump(true)` → `cmnd/greenhouse/Power1 ON`; parses Tasmota `SENSOR`, `STATE`, `RESULT`, `POWERn` into `{temperature, humidity, light}` / `{pump, fan, light, mister}` |
| `gateway/bridge/local_mqtt.py` | paho client on the local Mosquitto. Subscribes `greenhouse/#`, `tele/greenhouse/#`, `stat/greenhouse/#` and routes each topic to a callback |
| `gateway/bridge/coreiot_gateway.py` | paho client on CoreIOT using the gateway token. `v1/gateway/connect` (child devices), `/telemetry`, `/attributes`, `/rpc` (+ replies) |
| `gateway/main.py` | `Greenhouse` class: holds latest state, wires local ↔ cloud, pump safety, tank block. Also phase 3 parts |
| `gateway/mosquitto.conf` | listener 1883 on the LAN, anonymous (Mosquitto 2 is localhost-only by default) |
| `gateway/tests/test_tasmota_mapper.py` | unit tests for the mapper |
| `tools/simulator.py` | fake hub (2 pots + prediction) and fake Tasmota board (sensors, relays, rules) |
| `tools/fake_coreiot.py` | prints what the gateway sends to "CoreIOT" and can send an RPC; for testing with no account |
| `tools/test_broker.yaml` | `amqtt` broker config, used when Mosquitto isn't installed |

## How it works

```
simulator / real hub ──greenhouse/hub/pot/A──►┐
simulator / Tasmota ──tele/greenhouse/SENSOR──►│ Mosquitto :1883 ◄──► LocalMqtt ─┐
                     ◄──cmnd/greenhouse/PowerN─┘                                 │
                                                                     Greenhouse (main.py)
                                                                                 │
CoreIOT ◄── v1/gateway/connect|telemetry|attributes ── CoreIotGateway ◄─────────┘
        ──► v1/gateway/rpc {"device":"Relays","data":{"id":1,"method":"setPump","params":true}}
```

### Local MQTT contract (the hub firmware in phase 6 must follow this)

| Topic | Direction | Payload |
| --- | --- | --- |
| `greenhouse/hub/pot/A` and `/B` | hub → gw | `{"node":1,"moisture":45.2,"prediction":"water_soon","confidence":0.91,"seq":12,"fw_version":100,"sent_ms":...}` |
| `greenhouse/hub/status` | hub → gw | `{"fw_version":100,"uptime_s":..,"rssi":-58,"inference_us":820}` |
| `greenhouse/hub/cmd` | hub page → gw | `{"method":"setPump","params":true}` |
| `greenhouse/alarm` | Tasmota rule → gw | `tank_empty` / `tank_ok` |
| `tele/greenhouse/SENSOR` | Tasmota → gw, hub | `{"SHT3X":{"Temperature":..,"Humidity":..},"BH1750":{"Illuminance":..}}` |
| `tele/greenhouse/STATE`, `stat/greenhouse/RESULT`, `stat/greenhouse/POWERn` | Tasmota → gw | relay states |
| `cmnd/greenhouse/PowerN` | gw → Tasmota | `ON` / `OFF` |

Prediction labels (also the model's class order 0–3): `ok`, `water_soon`, `water_now`, `overwatered`.

### CoreIOT child devices

`Pot A` / `Pot B` (type Pot), `Climate`, `Relays`, `Hub`. Names and types live in
`gateway/config.yaml → child_devices`. They're re-announced on every reconnect.
Relay states are sent both as telemetry (history) and attributes (switch widget state).

### RPC handling

- `setPump/setFan/setLight/setMister(bool)` → Tasmota command, reply `{"success":true,"state":..}`.
  Params can be `true`, `"ON"`, `1` or `{"value":true}`.
- `getPump/getFan/...` → reply with the current bool (for ThingsBoard switch widgets).
- The RPC can target **any** child device; only the method matters (RuleChain sends it from Pot A/B).
- **Safety:** every `setPump(true)` arms a timer (`pump_max_seconds`, default 10 s) that turns the
  pump off even if the "off" RPC never comes. When the tank is empty the pump is refused with
  `{"success":false,"error":"tank_empty"}` and a running pump is stopped.
- Offline: paho queues up to 5000 messages while CoreIOT is unreachable and retries forever;
  the local side (Tasmota rules, gateway page) keeps working.

## Bugs found while testing

- Our RPC replies go out on `v1/gateway/rpc`, the topic we subscribe to. A local broker echoes
  them back → they were treated as new commands (fan turned itself off) and a bool reply crashed
  the paho thread. Fix: requests have the `id` *inside* `data`; anything with a top-level `id`
  (a reply) is ignored, and the handler is wrapped in try/except.

## How to run (no hardware)

```bash
mosquitto -c gateway/mosquitto.conf -v          # or: amqtt -c tools/test_broker.yaml
python tools/simulator.py                      # 1 s real = 1 min simulated
python -m gateway.main --config gateway/config.yaml
python -m pytest gateway/tests
```
Simulator controls (publish to the local broker): `sim/greenhouse/heat on|off`,
`sim/greenhouse/tank empty|full`, `sim/greenhouse/dry A`, `sim/greenhouse/wet A`.

## Open / next

- Real CoreIOT host + gateway token are needed to test T15 for real (phase 4 explains creating the device).
- Mosquitto install via winget was started; if it isn't in `C:\Program Files\mosquitto`, run the installer as admin.
