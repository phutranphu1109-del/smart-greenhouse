# Phase 10 – Bonus N07: self-hosted ThingsBoard CE

Status: **written, not run** (2026-11-10) – Docker is not installed on this PC.

## What's in it (`bonus/thingsboard-local/`)

- `docker-compose.yml` – official-style setup: `postgres:16` + `thingsboard/tb-node:3.9.1`,
  UI on 8080, MQTT on **host 1884** (Mosquitto keeps 1883), named volumes for DB + logs,
  DB password from `TB_POSTGRES_PASSWORD` in the root `.env` (`--env-file ../../.env`).
- `README.md` – install once (`INSTALL_TB=true LOAD_DEMO=true`), run, connect the gateway.

## How it fits

The gateway doesn't change: point `coreiot.host/port` at `localhost:1884` and use a gateway token
from the local ThingsBoard. The same setup steps (`coreiot/README.md`) apply, so it is also the
safest place to build the rule chain + dashboard and export their JSON.

## To check when Docker is available

- [ ] `tb-node:3.9.1` tag pulls (if not, use a current tag from Docker Hub)
- [ ] first-run install finishes, UI login works
- [ ] gateway connects on 1884, child devices appear → evidence `docs/evidence/N07_*.png`
