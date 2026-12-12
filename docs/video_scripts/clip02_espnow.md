# Clip 2 – ESP-NOW (T06)

- **Length:** about 1 min  ·  **Edit position:** clip 2 of 11
- **Board 2 must be:** the **soil node** (say "switch board 2" to Claude first)
- **How:** film without sound first, record the voice-over later (one audio file per shot)
- **Text on screen while editing:** "T06 – ESP-NOW"

## Before filming
- Pot A and Pot B probes in damp soil.
- Two serial monitors side by side: soil node (left), hub (right).
- VS Code open on `firmware/common/include/greenhouse_packet.h`, zoomed to 150 %.

---

## Shot 1 – What it is (≈ 10 s)

**Film:** the two boards on the desk (phone camera), or the system diagram.

**Voice-over:**
> "The soil node sends Pot B's moisture to the hub with ESP-NOW: directly from board to board, no router needed."

## Shot 2 – The code, quick look (≈ 10 s)

**Film:** `greenhouse_packet.h`, lines 7–10 highlighted.

**Voice-over:**
> "Each message has the pot number, the moisture, and a counter that goes up by one every time."

## Shot 3 – It works (≈ 25 s)

**Film:** both serial monitors. Wait until a new line appears on both.
Then pull Pot B's probe out of the soil, wait for the next line, and push it back.

**Voice-over:**
> "Left is the soil node sending, right is the hub receiving. Same value, same counter, and zero lost messages.
> When I pull the probe out of the soil, the hub gets the new value within ten seconds."

## Shot 4 – Hand-over (≈ 5 s)

**Film:** hold on the hub's serial monitor.

**Voice-over:**
> "Next, what the hub does with this reading."

---

**Lecturer must see:** the same counter number on both boards, "lost 0", and the value changing live.
