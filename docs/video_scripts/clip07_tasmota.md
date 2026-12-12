# Clip 7 – Tasmota: fan, grow light and rules on the board (T01)

- **Length:** about 50 s  ·  **Edit position:** clip 7 of 11
- **Boards:** **board 2 must run Tasmota** (ask Claude to flash it first, about 3 minutes)
- **How:** film without sound first, record the voice-over later (one audio file per shot)
- **Text on screen while editing:** "T01 – Tasmota device with sensor and rules"

## Before filming
- Board 2 on Tasmota, light sensor in **P0**, fan in **P2**.
- Browser tab: **http://172.20.10.3** (Tasmota page).
- VS Code open on `firmware/relay_board_tasmota/yolo_bit_setup.txt`.
- Phone ready to film board 2's LEDs and fan.

---

## Shot 1 – What it is (≈ 10 s)

**Film:** Tasmota main page (Toggle 2 = fan, T3 = grow light).

**Voice-over:**
> "This board runs Tasmota, open-source firmware. We didn't write code for it; we set its pins and rules
> from its console, and it talks MQTT to our gateway."

## Shot 2 – The rule (≈ 10 s)

**Film:** `yolo_bit_setup.txt`, line 31 (Rule2).

**Voice-over:**
> "This rule turns the grow light on when it gets dark during the day, and off again when it's bright."

## Shot 3 – Rule runs on the board (≈ 15 s)

**Film (phone):** cover board 2's light sensor with your hand → LEDs turn on. Uncover → LEDs turn off.
Optional: Tasmota **Tools → Console** showing `Power3 ON`.

**Voice-over:**
> "When I cover the sensor, the light turns on by itself. This runs on the board, with no laptop or cloud needed."

## Shot 4 – Controlled from the dashboard (≈ 10 s)

**Film:** press **Fan** on the CoreIOT dashboard → board 2's fan spins (phone), Toggle 2 shows ON. Press it off.

**Voice-over:**
> "The same board also takes commands from CoreIOT through the gateway."

## Shot 5 – Hand-over (≈ 5 s)

**Voice-over:**
> "Now the cloud side: the dashboard and the rules."

---

**Lecturer must see:** the Tasmota page, the rule, the LEDs switching when the sensor is covered, and the fan
answering a dashboard button.
