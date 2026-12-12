# Phase 4 – CoreIOT setup (T11, T12, T13, T14, T15)

Status: **live on CoreIOT and tested with the simulator** (2026-11-11). Only Telegram (needs the
bot token) and OTA packages (need a board) are still open.

## What CoreIOT is

`app.coreiot.io`, MQTT port 1883, **ThingsBoard PE 4.2.0** (read from `/api/system/info`). Knowing the
version is what made real JSON files possible: the rule chain was built from this server's own node
list and default configs, and the dashboard from widgets copied out of the tenant's "IoT Dashboard
demo". Both were imported through the UI, so the files in `coreiot/` are exactly what runs.

## What's on the tenant

| Thing | Name(s) | Notes |
| --- | --- | --- |
| Gateway device | `Greenhouse Gateway` (Is gateway ✓) | token in `gateway/config.yaml` (gitignored) |
| Child devices (auto-created by `v1/gateway/connect`) | `Pot A`, `Pot B`, `Climate`, `Relays`, `Hub` | relation `Created` from the gateway (T15 evidence) |
| Profiles | `Pot`, `Climate`, `Relays` → rule chain **Greenhouse**; `Hub` → Root | |
| OTA devices (T14) | `Soil Node A`, `Soil Node B` (profile `Soil Node`), `Hub Node` (profile `Hub Node`) | tokens in the two firmware `include/config.h` (gitignored) |
| Rule chain | `Greenhouse` – 31 nodes, 32 connections | `coreiot/rulechains/greenhouse.json` |
| Dashboard | `Greenhouse` – 20 widgets | `coreiot/dashboards/greenhouse.json` |

## How it was tested (simulator + gateway running, 2026-11-11)

| Test | Result |
| --- | --- |
| Pot B `prediction = water_now` | RPC `setPump(true)` → gateway → `cmnd/greenhouse/Power1 ON`; `setPump(false)` exactly 5 s later; `lastWatered` saved on Pot B |
| `sim/greenhouse/heat on` (35.5 °C) | alarm **High temperature** CRITICAL on Climate, details `{"temperature":35.5}` |
| `sim/greenhouse/tank empty` | alarm **Refill tank** MAJOR on Relays; tenant attribute `tankEmpty = true` |
| heat off / tank ok | both alarms → CLEARED (33 °C hysteresis works) |
| Dashboard Fan switch | RPC `setFan(true)` → `cmnd/greenhouse/Power2 ON` (the sim's Tasmota rule turns it off again below 30 °C – same as the real rule) |
| Every script node | run through CoreIOT's script tester (`/api/ruleChain/testScript`, TBEL) before import |

Bug found by the script tester: TBEL `parseInt` is 32-bit and overflows on ms timestamps, so the
30-min check used `parseFloat`, and `lastWatered` stores `metadata.ts` as a string.

## Rule chain design (matches PROJECT_CONTEXT)

1. **water now** + `lastWatered` > 30 min + tank not empty → RPC `setPump(true)`, delay 5 s,
   `setPump(false)`, save `lastWatered` (server attribute on the pot).
2. **water soon** → server attribute `notice` (dashboard shows it, no action).
3. **temperature > 35** → alarm "High temperature"; cleared below 33 (hysteresis).
4. **tank_empty** → alarm "Refill tank"; `tankEmpty` saved on the Tenant so branch 1 can read it.
   The gateway blocks the pump too (works offline).

New alarms → Telegram: token and chat id are read from **tenant server attributes**
`telegramBotToken` / `telegramChatId` (set via swagger, see `coreiot/README.md`), so no secret is in git.

## Still to do

- [x] Telegram (2026-11-11): bot @BrunoMUBot, tenant attributes `telegramBotToken` / `telegramChatId`
      set via REST. Test: `sim/greenhouse/heat on` 13:01:22 → alarm created 13:01:23 → message arrived
      on the phone. Still to do: screenshot `T13_telegram_alert.png`, time the phone notification (Ch. 4)
- [ ] OTA packages `soil_node` / `hub` 1.1.0 + test on boards (T14, phase 7)
- [ ] Wi-Fi SSID/password in `firmware/*/include/config.h`
- [ ] Screenshots → `docs/evidence/T11_dashboard.png`, `T12_rulechain.png`, `T13_alarms.png`, `T15_child_devices.png`
- [ ] Dashboard uses device ids – on another tenant, re-pick the devices after import
