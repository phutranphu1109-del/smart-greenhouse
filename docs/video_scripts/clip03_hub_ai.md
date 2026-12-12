# Clip 3 – AI on the hub + hub web page (T04, T07)

- **Length:** about 1 min 15 s  ·  **Edit position:** clip 3 of 11
- **Board 2 can be:** anything (only the hub is used)
- **How:** film without sound first, record the voice-over later (one audio file per shot)
- **Text on screen while editing:** "T04 – TinyML on the device", later "T07 – Hub web page"

## Before filming
- Pot A probe **out of the soil** at first (so the AI says "water now"), a cup of water or damp soil ready.
- Hub serial monitor open (COM11).
- VS Code open on `firmware/hub/src/inference.cpp`, zoomed to 150 %.
- Browser tab: http://172.20.10.2 (hub page).

---

## Shot 1 – What it does (≈ 10 s)

**Film:** the hub board (phone camera) or the system diagram, hub box.

**Voice-over:**
> "The hub runs a small AI model right on the board. Every minute it decides for each pot: ok, water soon,
> water now, or overwatered."

## Shot 2 – The code, quick look (≈ 10 s)

**Film:** `inference.cpp`, scroll slowly over lines 45–53.

**Voice-over:**
> "This is where the model runs, using TensorFlow Lite on the ESP32. The whole model is only 3.5 kilobytes."

## Shot 3 – It works: dry pot (≈ 15 s)

**Film:** the hub serial monitor. Wait for a line like
`[ml] pot A: m=0.0 … -> water_now (0.93) 232 us`, then point at it with the mouse.

**Voice-over:**
> "Pot A is dry right now, so the model says 'water now', 93 percent sure. It took about 230 microseconds."

## Shot 4 – It works: after watering (≈ 15 s)

**Film:** push the probe into damp soil (phone camera), then the serial monitor until the next `[ml]` line
(up to 1 minute; cut the waiting out when editing).

**Voice-over:**
> "After the pot is watered, the next prediction changes by itself."

## Shot 5 – Hub web page, T07 (≈ 20 s)

**Film:** browser at http://172.20.10.2. Move the mouse over Pot A, the prediction, and the buttons.

**Voice-over:**
> "The hub also hosts its own web page, straight from the board. It shows both pots with the AI result and has
> buttons for the relays. It works on the local network, even without internet."

## Shot 6 – Hand-over (≈ 5 s)

**Film:** hold on the hub page.

**Voice-over:**
> "Next, how we made this AI model."

---

**Lecturer must see:** the prediction and the microseconds in the serial log, the prediction changing after
watering, and the page loading from the hub's own address (172.20.10.2).
