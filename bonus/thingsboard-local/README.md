# N07 – self-hosted ThingsBoard CE (bonus)

ThingsBoard CE (the platform CoreIOT is built on) running in Docker on the gateway laptop.
Uses: the N07 bonus, a local test server when CoreIOT is unreachable, and a place to build the
rule chain / dashboard and export the JSON (`coreiot/`).

## Run

Needs Docker Desktop (Windows: WSL 2 backend) and ~4 GB free RAM.

```bash
cd bonus/thingsboard-local
# once: create the DB + demo accounts
docker compose --env-file ../../.env run --rm -e INSTALL_TB=true -e LOAD_DEMO=true thingsboard-ce
docker compose --env-file ../../.env up -d
```

Open http://localhost:8080 – demo login `tenant@thingsboard.org` / `tenant` (change it!).
The DB password comes from `TB_POSTGRES_PASSWORD` in the repo-root `.env`.

## Use it with the greenhouse

1. Create the gateway device as in `coreiot/README.md` §1, copy its token.
2. In `gateway/config.yaml`: `coreiot: {host: localhost, port: 1884, gateway_token: <token>}`.
3. `python -m gateway.main` → child devices appear. Everything in `coreiot/README.md` works the same.
4. For the measurement tools: `.env` → `COREIOT_URL=http://localhost:8080` + the tenant login.

Stop: `docker compose down` (data stays in the `tb-postgres-data` volume; `down -v` deletes it).

Evidence for N07: `docker ps`, the UI with the greenhouse devices, `docs/evidence/N07_*.png`.
