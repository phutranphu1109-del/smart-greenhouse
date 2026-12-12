# CoreIOT setup (F04, F05, F07, F08 / T11, T12, T13, T14, T15)

CoreIOT (app.coreiot.io, MQTT port 1883) runs **ThingsBoard PE 4.2.0** (checked 2026-11-11 via
`/api/system/info`). The JSON files in this folder are in that version's format and are **live on
our tenant** – the quickest setup is to import them:

| File | How to import | What it is |
| --- | --- | --- |
| `rulechains/greenhouse.json` | Rule chains → + → Import rule chain → ✓ save | 31 nodes, all 4 branches + Telegram |
| `dashboards/greenhouse.json` | Dashboards → + → Import dashboard | 20 widgets (see §4) |
| `device_profiles/*.json` | reference only (profiles are auto-created, see §2) | Pot/Climate/Relays → Greenhouse chain |

⚠️ The dashboard points at our devices **by id**. On a new tenant, import it and then re-pick the
device in each widget (or rebuild with the table in §4). The rule chain has no ids, it imports anywhere.

Scripts in `rulechains/scripts/` are the source of the script nodes. They run as **TBEL** (CoreIOT's
default): use `!= null` instead of `undefined`, `metadata.ts` instead of `Date.now()`, and
`parseFloat` for ms timestamps (TBEL `parseInt` is 32-bit and overflows – found by testing).
The manual steps below are kept so the report can explain each node.

Screenshots go to `docs/evidence/` named by T-code (`T12_rulechain.png`, `T15_child_devices.png` …).

---

## 1. Gateway device + child devices (T15)

1. **Devices → + → Add new device**: name `Greenhouse Gateway`, tick **Is gateway**.
2. Open it → **Copy access token** → put it in `gateway/config.yaml → coreiot.gateway_token`,
   and the CoreIOT host in `coreiot.host` (the MQTT host shown in the device's "Check connectivity").
3. Start the gateway (`python -m gateway.main`). Within seconds CoreIOT creates the children
   `Pot A`, `Pot B`, `Climate`, `Relays`, `Hub` under the gateway (they appear with type = profile).
   Evidence: Devices list filtered by the gateway, and the gateway's **Relations** tab.

## 2. Device profiles (T11)

`v1/gateway/connect` sends `type`, so CoreIOT auto-creates profiles `Pot`, `Climate`, `Relays`,
`Hub` the first time. Then edit each one:

| Profile | Rule chain | Notes |
| --- | --- | --- |
| Pot | `Greenhouse` | keys: `moisture`, `prediction`, `confidence`, `seq`, `hours_to_water`, `dry_rate_per_h`, `event` |
| Climate | `Greenhouse` | `temperature`, `humidity`, `light` |
| Relays | `Greenhouse` | `pump`, `fan`, `light`, `mister`, `tank_empty` |
| Hub | default | `fw_version`, `uptime_s`, `rssi`, `inference_us` |
| Soil Node | default | create by hand; the 2 soil nodes are **direct** devices (own token) used only for OTA (T14) |

(Setting the rule chain on the profile means only greenhouse devices go through our chain.)

## 3. Rule chain "Greenhouse" (T12, T13)

**Rule chains → + → Create new** `Greenhouse`. Add nodes as below; "script" nodes use the files in
`rulechains/scripts/` (pick JavaScript or TBEL – the scripts use syntax valid in both).

```
Input
 └─ message type switch ──Post telemetry──┬─ save timeseries                (keep history!)
                                          ├─ [A] filter "Has prediction?"   (Pot)
                                          ├─ [B] filter "Temp > 35?"        (Climate)
                                          └─ [C] filter "Tank message?"     (Relays)
```

### Branch A – auto watering + "water soon" notice (F04, F03)

```
[A] Has prediction? ─True─┬─ transform 05_notice.js ─► save attributes (server)          (branch 2)
                          └─ originator attributes (server: lastWatered)
                              ─► tenant attributes (tankEmpty → metadata "tankEmpty")
                              ─► filter 01_is_water_now.js ─True─┬─ transform 02_pump_on.js ─► rpc call request
                                                                 ├─ transform 04_last_watered.js ─► save attributes (server)
                                                                 └─ delay 5 s ─► transform 03_pump_off.js ─► rpc call request
```
- **originator attributes**: Server attributes = `lastWatered` (arrives as `metadata.ss_lastWatered`).
- **tenant attributes**: source `tankEmpty` → target `tankEmpty`.
- **rpc call request**: timeout 10 s. The RPC goes to Pot A/B; the gateway accepts `setPump`
  from any child device.
- **delay**: 5 seconds (if your version has no "delay" node, skip it – the gateway's
  `pump_max_seconds` turns the pump off anyway; set it to 5).

### Branch B – high temperature alarm (F05, T13)

```
[B] Temp > 35? ─True─► create alarm (type "High temperature", CRITICAL, details 07_alarm_details.js)
               ─False─► filter "Temp < 33?" ─True─► clear alarm (type "High temperature")
```

### Branch C – tank empty (F04, T13)

```
[C] Tank message? ─True─┬─ change originator (Tenant) ─► transform 09_tank_attr.js ─► save attributes (server)
                        └─ filter "Tank empty?" ─True─► create alarm ("Refill tank", MAJOR)
                                                ─False─► clear alarm ("Refill tank")
```
The gateway **also** refuses `setPump(true)` while the tank is empty, so the pump is blocked
even if CoreIOT is offline.

### Notifications (T13)

Connect the **Created** output of both create-alarm nodes to:
```
tenant attributes (telegramBotToken → botToken, telegramChatId → chatId)
 ─► transform 08_telegram.js ─► rest api call  POST https://api.telegram.org/bot${botToken}/sendMessage
                                               header Content-Type: application/json
```
- Create the bot with @BotFather, get the chat id from `https://api.telegram.org/bot<TOKEN>/getUpdates`
  after sending the bot a message.
- **Store them as Tenant server attributes**, not in the chain, so the exported rule chain JSON
  never contains the secret. A tenant admin has no "Tenant" page in the CoreIOT UI, so use the
  built-in API page:
  1. Open `https://app.coreiot.io/swagger-ui/` → **Authorize** → log in with your CoreIOT account.
  2. **telemetry-controller → POST `/api/plugins/telemetry/{entityType}/{entityId}/attributes/{scope}`**
     → Try it out: `entityType` = `TENANT`, `entityId` = your tenant id (ours:
     `09d41fb0-d133-11f1-9298-f795494fee72`, shown by `GET /api/auth/user`), `scope` = `SERVER_SCOPE`,
     body `{"telegramBotToken": "<token from BotFather>", "telegramChatId": "<chat id>"}` → Execute.
  3. Test: `mosquitto_pub -t sim/greenhouse/heat -m on` with the simulator running → message in Telegram.
- If your CoreIOT has the **Notification center**, you can instead add a notification rule
  "Alarm → created" to email / web / mobile app. Either is fine for T13.
- Measure alert latency: `mosquitto_pub -t sim/greenhouse/heat -m on` (or hairdryer) and time
  the threshold crossing vs. the phone notification (Ch. 4).

## 4. Dashboard "Greenhouse" (T11)

**Dashboards → + → Create new** (or start from a template, then edit). Entity aliases:
`Pot A`, `Pot B`, `Climate`, `Relays` (single entity each), and `Pots` (device type = Pot).

| Widget | Datasource / keys | Notes |
| --- | --- | --- |
| Time-series line chart | Pots → `moisture`, plus `hours_to_water` | moisture per pot, last 24 h |
| Value card / "Status" ×2 | Pot A / Pot B → `prediction`, `confidence` | colour by value: ok green, water_soon yellow, water_now red, overwatered blue |
| Attribute card ×2 | Pot A / Pot B → server attr `notice`, `lastWatered` | the "water soon" notice (branch 2) |
| Gauges ×3 | Climate → `temperature`, `humidity`, `light` | |
| Switch control ×4 | Relays → RPC `setPump` / `setFan` / `setLight` / `setMister` | "Retrieve value" method: `getPump` …, or "subscribe to attribute" `pump` … |
| Timeseries table | Relays → `pump` | watering history (each ON row = one watering) |
| Alarms table | Pots + Climate + Relays | High temperature, Refill tank |
| Value card | Hub → `fw_version`, `inference_us` | proves which firmware runs (T14) |

Evidence: full dashboard screenshot + a switch click turning the relay (Ch. 4 button→relay latency).

## 5. OTA for the soil nodes (T14)

1. Create the 2 soil nodes as normal devices `Soil Node A`, `Soil Node B`, profile `Soil Node`;
   copy each token into its `firmware/soil_node/include/config.h`.
2. Build v1.1: set `-D FW_VERSION=110` in `firmware/soil_node/platformio.ini`, `pio run`,
   take `.pio/build/yolo_uno/firmware.bin`, rename to `soil_node_v1.1.bin`.
3. **OTA updates → + →** title `soil_node`, version `1.1.0`, profile `Soil Node`, type Firmware,
   upload the .bin (checksum auto).
4. **Device profiles → Soil Node → Firmware** = `soil_node 1.1.0` → all soil nodes get it.
5. Serial log shows `fw_version 100` → download → reboot → `fw_version 110`
   (evidence `docs/evidence/T14_ota_v1_to_v2.png`). Details in `firmware/soil_node` (phase 7).

## Testing without CoreIOT

Run two local brokers (`tools/test_broker.yaml`, second one on port 1884), point the gateway at
`localhost:1884` and use `python tools/fake_coreiot.py` to watch messages and send RPCs. The
rule chain itself can only be tested on CoreIOT (or the self-hosted ThingsBoard, N07).
