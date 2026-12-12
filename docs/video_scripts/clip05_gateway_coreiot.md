# Clip 5 – Gateway to CoreIOT, one device per pot (T08, T15)

- **Length:** about 50 s  ·  **Edit position:** clip 5 of 11
- **Boards:** hub on (Pot A or Pot B sending)
- **How:** film without sound first, record the voice-over later (one audio file per shot)
- **Text on screen while editing:** "T08 – MQTT to CoreIOT", "T15 – IoT Gateway model"

## Before filming
- VS Code open on `gateway/bridge/coreiot_gateway.py`, zoomed to 150 %.
- CoreIOT tab on **Entities → Devices**.

---

## Shot 1 – What the gateway does (≈ 10 s)

**Film:** the system diagram, the gateway box in the middle.

**Voice-over:**
> "The boards talk to a small Python gateway on the laptop. The gateway is the only thing that talks to the cloud."

## Shot 2 – The code, quick look (≈ 15 s)

**Film:** `coreiot_gateway.py`, the comment at the top (lines 3–6), then lines 52 and 83.

**Voice-over:**
> "It uses the ThingsBoard gateway API: one message to announce each device, one to send its readings,
> and one channel for commands coming back."

## Shot 3 – It works: devices in CoreIOT (≈ 20 s)

**Film:** CoreIOT **Devices** list. Point at Pot A, Pot B, Climate, Relays, Hub, all **Active**.
Click **Pot B → Latest telemetry** and show `moisture` updating.

**Voice-over:**
> "In CoreIOT every pot, the climate sensors, the relays and the hub show up as their own device, all created
> by the gateway. Here is Pot B's moisture, updated a few seconds ago."

## Shot 4 – Hand-over (≈ 5 s)

**Voice-over:**
> "The gateway also does a bit of AI of its own."

---

**Lecturer must see:** the `v1/gateway/...` topics in the code, and several child devices **Active** in
CoreIOT with fresh telemetry.
