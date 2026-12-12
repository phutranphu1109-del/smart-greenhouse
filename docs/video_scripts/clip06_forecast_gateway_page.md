# Clip 6 – Forecast + gateway web page (T09, T10)

- **Length:** about 50 s  ·  **Edit position:** clip 6 of 11
- **Boards:** hub on
- **How:** film without sound first, record the voice-over later (one audio file per shot)
- **Text on screen while editing:** "T09 – AI on the gateway", "T10 – Gateway web UI"

## Before filming
- VS Code open on `gateway/ai/forecast.py`, zoomed to 150 %.
- Browser tab: **http://localhost:5000** (gateway page).
- **Don't press Fan** unless you want it to spin (your choice).

---

## Shot 1 – Forecast code (≈ 15 s)

**Film:** `forecast.py`, lines 20–34 (the `forecast_hours` function, point at `np.polyfit`).

**Voice-over:**
> "The gateway keeps six hours of history and fits a straight line through it, to estimate how many hours are
> left until each pot drops to thirty percent."

## Shot 2 – Gateway page (≈ 20 s)

**Film:** http://localhost:5000. Move the mouse over: both pots, the **"Forecast: needs water in ~X h"** line, temperature and light,
the history chart.

**Voice-over:**
> "This is the gateway's own web page. It shows both pots, the forecast in hours, the climate, and the history
> chart stored in a local database."

## Shot 3 – A button works (≈ 10 s)

**Film:** press **Light** ON. Show the LEDs on the hub board light up (phone camera, or point at the
status changing on the page). Press it OFF again.

**Voice-over:**
> "The four buttons switch the pump, fan, grow light and mister directly, even without the internet."

## Shot 4 – Hand-over (≈ 5 s)

**Voice-over:**
> "Next, the relay board running Tasmota."

---

**Lecturer must see:** the forecast in hours on the page, the history chart, and a button that really
switches something.
