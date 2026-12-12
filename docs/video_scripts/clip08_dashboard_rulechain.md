# Clip 8 – Dashboard + rule chain: automatic watering (T11, T12)

- **Length:** about 1 min 10 s  ·  **Edit position:** clip 8 of 11
- **Boards:** hub + soil node (Pot B)
- **How:** film without sound first, record the voice-over later (one audio file per shot)
- **Text on screen while editing:** "T11 – CoreIOT dashboard", "T12 – Rule chain"

## Before filming
- CoreIOT tabs: the **Greenhouse dashboard**, and the **Greenhouse rule chain** (press "fit to screen").
- Browser full screen (F11).
- Pot B probe in damp soil (reads above 40 %).
- Auto-watering runs **at most once every 30 min**. If it watered recently, wait or ask Claude to reset it.

---

## Shot 1 – Dashboard tour (≈ 20 s)

**Film:** the dashboard. Move the mouse over: moisture of both pots, the AI prediction, temperature, humidity,
light, the four switches, the chart, the alarm list.

**Voice-over:**
> "This is our CoreIOT dashboard: both pots with the AI prediction, the climate, the switches for the four
> relays, the moisture history and the alarms."

## Shot 2 – Rule chain (≈ 20 s)

**Film:** the rule chain. Point at the top row (watering), then the middle (temperature alarm), then the
Telegram part on the right.

**Voice-over:**
> "The rule chain makes the decisions. When the hub predicts 'water now', it checks that the pot wasn't watered
> in the last thirty minutes and the tank isn't empty, then runs the pump for five seconds.
> Other branches raise alarms and send Telegram messages."

## Shot 3 – It works (≈ 25 s)

**Film:** pull Pot B's probe out of the soil (phone). On the dashboard: Pot B moisture drops, AI shows
**water_now**, then the **Pump** switch turns ON and goes OFF about 5 s later.
Cut the waiting out when editing (up to 1 minute).

**Voice-over:**
> "When I pull the probe out, the hub predicts 'water now', and the rule chain switches the pump on for five
> seconds, all by itself."

## Shot 4 – Hand-over (≈ 5 s)

**Voice-over:**
> "And when something goes wrong, we get an alarm."

---

**Lecturer must see:** the dashboard with live values, the rule chain, and the pump switching on and off by
itself after a "water now" prediction.

**Note:** the pump is simulated today (no water). Say so if asked: the command really goes out, the switch
shows it, but no real pump is connected.
