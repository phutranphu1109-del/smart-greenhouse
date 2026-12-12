# Clip 9 – Heat alarm and Telegram (T13)

- **Length:** about 40 s  ·  **Edit position:** clip 9 of 11
- **Boards:** not needed (the temperature is simulated)
- **How:** film without sound first, record the voice-over later (one audio file per shot)
- **Text on screen while editing:** "T13 – Alarms and notifications"

## Before filming
- CoreIOT tab on **Alarms** (or the dashboard's alarm list).
- Phone with Telegram open on the bot chat.
- To start and stop the heat, tell Claude "heat on" / "heat off" (or run
  `mosquitto_pub -h 172.20.10.5 -t sim/greenhouse/heat -m on`, then `-m off`).

---

## Shot 1 – Make it hot (≈ 10 s)

**Film:** the dashboard temperature tile while the heat is turned on: it jumps from about 29 °C to about 38 °C.

**Voice-over:**
> "Let's make the greenhouse too hot. The temperature goes above thirty-five degrees."

## Shot 2 – Alarm + Telegram (≈ 15 s)

**Film:** the alarm list shows **High temperature – Critical – Active**. Then the phone: the Telegram message.

**Voice-over:**
> "CoreIOT raises a critical alarm, and a Telegram message arrives on my phone."

## Shot 3 – It clears (≈ 10 s)

**Film:** heat off → temperature goes below 33 °C → the alarm status changes to **Cleared**.

**Voice-over:**
> "When it cools below thirty-three degrees, the alarm clears by itself."

## Shot 4 – Hand-over (≈ 5 s)

**Voice-over:**
> "Last feature: updating the firmware over the air."

---

**Lecturer must see:** the alarm going Active, the Telegram message, and the alarm becoming Cleared.
