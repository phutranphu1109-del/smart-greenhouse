# Phase 3 – Gateway extras: history, forecast, web page (T09, T10)

Status: **done, tested with the simulator** (2026-11-10). Forecast unit tests pass (6 tests).

## What's in it

| File | What it does |
| --- | --- |
| `gateway/storage/history.py` | SQLite: `telemetry(ts, device, key, value)` long format + `events(ts, kind, detail)`. Thread-safe (one lock). Prunes > 14 days |
| `gateway/ai/forecast.py` | F09/T09: `forecast_hours(points, 30)` linear fit on 6 h → hours until 30 %; `detect_events()` → `manual_watering`, `sensor_fault` |
| `gateway/web/app.py` | Flask: `/`, `/api/state`, `/api/history?device=&key=&hours=`, `/api/events`, `POST /api/relay/<pump|fan|light|mister>` `{"on":true}` |
| `gateway/web/templates/index.html`, `static/app.js`, `static/style.css` | The page: pot cards with prediction badge + forecast, climate, 4 buttons, moisture chart (own canvas code, **no CDN → works offline**), event table |
| `gateway/tests/test_forecast.py` | tests for the fit, the watering reset and the event rules |

## How it works

- Every value the gateway forwards is also written to SQLite (`Greenhouse.forward`).
- Events stored: `watering` (with source: CoreIOT, gateway page, hub page), `prediction` changes,
  `alarm` (tank), `forecast` (< 3 h left), `manual_watering`, `sensor_fault`.
- **Forecast (every `forecast.interval_minutes`, default 10):** take the last 6 h of `moisture`,
  drop everything before the last jump > 5 % (a watering), `numpy.polyfit(hours, moisture, 1)`,
  then `hours = (30 - now_value) / slope`. Needs ≥ 6 points over ≥ 30 min, otherwise
  `forecast_status = "no_trend"`. Sent to the pot device as telemetry:
  `hours_to_water`, `dry_rate_per_h`, `forecast_status`. (No nulls – ThingsBoard rejects them.)
- **Event rules** run on every pot message using the 2 newest readings; sent as telemetry
  `event` on the pot device (RuleChain / dashboard can show it).
- The page polls `/api/state` every 2 s and history/events every 15 s. Buttons call the same
  `Greenhouse.do_command` as CoreIOT RPCs, so the pump timer and tank block apply here too.

## Notes for the report (Ch. 3, T09/T10)

- T09 is "AI on the gateway analysing data, detecting events and sending results to the server":
  the trend forecast + the two event detectors, results go up as telemetry.
- The forecast uses wall-clock time. With the simulator at `--speed 60` the slope is per *real*
  hour, so give it ≥ 30 real minutes of data before expecting a number.

## Run

`python -m gateway.main` then open http://localhost:5000 (or http://<gateway-ip>:5000 from a phone).
