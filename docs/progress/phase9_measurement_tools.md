# Phase 9 – Measurement tools for report Chapter 4

Status: **done**; `local-rpc` and `packet_loss.py` tested with the simulator (2026-11-10). The
cloud modes (`rpc`, `sensor`, `alarm`) need a CoreIOT login in `.env` – not tested yet.

## Tools

| Command | Measures | How | Target |
| --- | --- | --- | --- |
| `python tools/packet_loss.py --minutes 60 --label "2 m"` | ESP-NOW loss per pot | seq gaps in `greenhouse/hub/pot/+`; also packet interval mean/min/max, node resets | < 2 % |
| `python tools/measure_latency.py local-rpc` | gateway page button → relay | POST `/api/relay/fan`, wait for `stat/greenhouse/POWER2` | < 2 s |
| `python tools/measure_latency.py rpc` | dashboard switch → relay | CoreIOT REST `POST /api/plugins/rpc/twoway/<Relays id>` (same call the switch widget makes), wait for `stat/…/POWER2` | < 2 s |
| `python tools/measure_latency.py sensor` | sensor → dashboard | local arrival time of `seq` on `greenhouse/hub/pot/A` vs when CoreIOT's latest `seq` shows it (REST polling every 200 ms) | < 3 s |
| `python tools/measure_latency.py alarm` | > 35 °C → alarm | `greenhouse/climate/temperature` (Rule1) time vs alarm `createdTime` on Climate | < 10 s (+ phone notification by stopwatch) |

All print `n, mean, min, max`; default 15 runs (`--runs`). Cloud modes read `COREIOT_URL`,
`COREIOT_USER`, `COREIOT_PASSWORD` from `.env` (added to `.env.example`), stdlib `urllib` only.

## Test results with the simulator (not report numbers!)

- local-rpc: n=5, mean 49 ms, min 16 ms, max 149 ms.
- packet loss with `--loss 0.05`: 6.5 % measured (small sample) – the counter works.

## Gotcha

On Windows, `http://localhost:…` from Python first tries IPv6 (`::1`), Flask only listens on
IPv4, so every request waited ~2 s → first measurement showed a fake 2 s latency. Default is now
`http://127.0.0.1:5000`. (Browsers aren't affected the same way.)

## Not automated

- OTA time (start → reboot): read the timestamps in the serial log.
- Model accuracy / size / inference time: `trainer.py` + `exporter.py` output and the hub's
  `[ml] … us` serial line / `inference_us` in hub status.
- Water per watering: measuring cup, 10 runs.
- Sensor → dashboard "true" latency would start at the soil node; soil nodes have no clock, so
  we start at the hub's MQTT publish (the ESP-NOW hop is a few ms).
