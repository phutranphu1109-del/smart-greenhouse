# Clip 10 – Firmware update over the air (T14)

- **Length:** about 1 min  ·  **Edit position:** clip 10 of 11
- **Boards:** **board 2 running the soil node** (Pot B)
- **How:** film without sound first, record the voice-over later (one audio file per shot)
- **Text on screen while editing:** "T14 – OTA firmware update from CoreIOT"

## Before filming
- Ask Claude to **build version 1.0.2** of the soil node (board 2 already runs 1.0.1).
- Board 2's serial monitor open (COM16).
- CoreIOT tabs: **OTA updates**, and **Devices → Soil Node B**.

---

## Shot 1 – Before (≈ 10 s)

**Film:** board 2's serial monitor, the boot line showing **fw 1.0.1**.

**Voice-over:**
> "Board 2, our soil node, is running firmware version 1.0.1."

## Shot 2 – Upload the new version (≈ 15 s)

**Film:** CoreIOT **OTA updates → +**. Title `soil_node`, version `1.0.2`, profile Soil Node, upload the `.bin`
file Claude gives you, **Add**.

**Voice-over:**
> "We upload version 1.0.2 to CoreIOT."

## Shot 3 – Send it to the board (≈ 10 s)

**Film:** **Devices → Soil Node B → edit**, set **Assigned firmware** to `soil_node 1.0.2`, **Save**.

**Voice-over:**
> "Then we assign it to the device. No cable needed."

## Shot 4 – It updates itself (≈ 20 s)

**Film:** the serial monitor: `DOWNLOADING` with the bytes counting up, then `VERIFIED`, `UPDATING`, reboot,
and the new boot line with **1.0.2**, then `UPDATED`. Speed up the download (about 1.5 min) 4× when editing.
Finish on CoreIOT showing `current_fw_version 1.0.2`, `fw_state UPDATED`.

**Voice-over:**
> "The board downloads the file over Wi-Fi, checks it, installs it and restarts. It now runs 1.0.2, and
> CoreIOT shows the update as done."

## Shot 5 – Hand-over (≈ 5 s)

**Voice-over:**
> "That's every part. A quick summary."

---

**Lecturer must see:** the old version, the package in CoreIOT, the download progress, and the new version
after the restart (on the board and in CoreIOT).

**Code to show if asked:** `firmware/common/src/ota_client.cpp`, lines 81–125 (write the update, check it, restart).
