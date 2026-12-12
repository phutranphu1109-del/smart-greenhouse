# Editing brief: Smart Greenhouse demo video

You are editing a course demo video for an IoT project: a smart greenhouse on CoreIOT. All the footage
and voice-overs are recorded. Your job is to cut, sync, label and join them into **one final MP4**.
Read the whole brief before touching any file.

## 0. Ground rules

- **Never modify or delete the original files.** Work on copies in `D:\Downloads\smart-greenhouse\videos\work\`.
  Write the result to `D:\Downloads\smart-greenhouse\videos\final\`.
- **Tool:** ffmpeg plus ffprobe. They are **not installed** on this laptop. Ask the user before installing.
  The suggested way is `winget install --id Gyan.FFmpeg -e`, then open a new terminal so it is on PATH.
  For speech timestamps you may use `faster-whisper` (Python 3.12 venv at
  `D:\Downloads\smart-greenhouse\.venv`). Ask before installing that too.
- **Check with the user at two points**, before doing all of it:
  1. after you finish **clip 2 only**: show 3–4 still frames and give its length;
  2. after the full join: give the chapter list (section 7).
- If anything in this brief doesn't match what you see in the footage, **stop and ask**. Don't guess.

## 1. Source files

All of them are in `D:\Downloads\smart-greenhouse\videos\`.

| # | Screen recording (OBS) | Length | Voice-over (phone, .m4a) | Length |
|---|---|---|---|---|
| 1 | `intro.mp4` | 2:59 | **none**, see section 5 | – |
| 2 | `clip2.mp4` | 0:56 | `Clip 2.m4a` | 0:55 |
| 3 | `clip3.mp4` | 1:21 | `Clip 3.m4a` | 1:19 |
| 4 | `clip4.mp4` | 3:02 | `Clip 4.m4a` | 1:42 |
| 5 | `clip5.mp4` | 0:25 | `Clip 5.m4a` | 0:24 |
| 6 | `clip6.mp4` | 0:55 | `Clip 6.m4a` | 0:52 |
| 7 | `clip7.mp4` | 0:50 | `Clip 7.m4a` | 0:51 |
| 8 | `clip8.mp4` | 0:49 | `Clip 8.m4a` | 0:48 |
| 9 | `clip9.mp4` | 0:56 | `Clip 9.m4a` | 0:54 |
| 10a | `clip10.mp4` | 2:15 | `Ckip 10.m4a` (the typo is in the real file name) | 1:49 |
| 10b | `clip10con.mp4` | 0:23 | `Clip 10con.m4a` | 0:25 |
| 11 | none | – | none | – |

**Real-life phone clips** (iPhone .MOV, probably HEVC and possibly HDR): `IMG_8182.MOV` (0:17),
`IMG_8183.MOV` (0:20), `IMG_8184.MOV` (0:42), `IMG_8185.MOV` (0:41), `IMG_8198.MOV` (0:11).
What each one shows is **not known yet**; see step 2.

What was said in each clip is in `D:\Downloads\smart-greenhouse\docs\video_scripts\clipNN_*.md`. Lines
starting with `>` are the voice-over text, and `**Show:**` says what is on screen at that moment. The real
recordings follow these scripts closely, but not word for word.

## 2. Step 1: inspect everything first

1. Run `ffprobe` on every file: resolution, fps, rotation, colour transfer (HDR or not), and whether it has an
   audio stream and how loud it is.
2. **Phone clips:** take one frame per second (`ffmpeg -i IMG_xxxx.MOV -vf fps=1 work/frames/IMG_xxxx_%03d.jpg`)
   and look at the frames. Write a one-line description per clip (for example "hand covers the light sensor,
   LED ring turns on") into `work/phone_clips.md`.
3. **OBS clips:** take one frame every 2 s and look at the first and last 10 s of each clip closely (section 3).
4. **Voice-overs:** transcribe each `.m4a` with word or segment timestamps (faster-whisper, model `small`,
   language `en`) into `work/transcripts/clipN.json`.

## 3. Step 2: trim the start and end of every OBS clip

Every OBS recording starts and ends with the user clicking **Start/Stop Recording** in OBS or switching
windows. Cut those parts off.

- **Start:** find the first frame where the content for the first shot is steady on screen (the right
  page or window, no OBS window, no Alt-Tab). Usually within the first 1–5 s.
- **End:** find the last frame before the OBS window, the taskbar click or the window switch appears.
  Usually within the last 1–5 s.
- When unsure, cut a little more rather than less.

## 4. Step 3: sync each voice-over to its screen recording

**The voice is the master.** Never cut or speed up the voice, except to remove silence longer than 1.5 s at
its very start or end. Fit the video to the voice:

1. For every voice-over sentence (transcript), find the moment in the video where the matching `**Show:**`
   content appears. Example from clip 8: "the rule chain switches the pump on" goes where the Pump switch
   flips ON.
2. Each sentence should start at or just before the matching moment on screen. Within ±1 s is fine.
3. **Video longer than the voice for a shot:** cut out the waiting (loading, a progress bar, the mouse not
   moving). The big ones:
   - **clip 4:** the model training progress, about 1 min 20 s. Keep the click on Train and the final accuracy
     and confusion matrix.
   - **clip 10a:** the OTA download counting up. Keep the first seconds of `DOWNLOADING`, then jump to
     `VERIFIED` → `UPDATING` → reboot → `fw_version 102 (1.0.2)` / `UPDATED`.

   Where a cut skips time, put a small text tag **"⏩ later"** in the top-right corner of the video for 1.5 s
   after the cut, so the viewer knows time was skipped.
4. **Video shorter than the voice for a shot:** hold the last frame of that shot (freeze frame) until the
   sentence ends. Never slow the video down.
5. **Mute the OBS audio tracks** (they are system or mic noise), except in the intro; see section 5.
6. Voice loudness: normalise every voice-over to **-16 LUFS** (`loudnorm=I=-16:TP=-1.5:LRA=11`) and apply a
   light high-pass at 80 Hz to remove phone rumble.

## 5. Special cases

- **Intro (clip 1):** there is no separate voice file. Check whether `intro.mp4` has speech in its own audio.
  - If it does: keep that audio, trim the start and end (section 3), and cut long silent pauses (> 2 s) out
    of video and audio together.
  - If it is silent: **ask the user**. Don't invent narration.
- **Clip 10a + 10b:** treat them as one section, 10a followed by 10b, under one title.
- **Clip 11 (wrap-up):** not recorded. End the video with a 6 s **end card** instead: dark background and
  centred white text, "Smart Greenhouse – HCMUT IoT project" / "Thank you for watching". No audio, or a
  0.5 s fade.

## 6. Step 4: the overlays

### Title on every section
A bar across the **top** of the frame for the **whole section**:
- semi-transparent black box (`drawbox` black@0.55), full width, height about 7 % of the frame height;
- white text, left-aligned with a 30 px margin, font `C:/Windows/Fonts/segoeuib.ttf` (Segoe UI Bold),
  about 3.2 % of the frame height;
- in ffmpeg `drawtext`, escape the colon in `C\:/Windows/...`, and in the text escape `:` and `'`, or put
  the text in a file and use `textfile=`.

| Section | Title text |
|---|---|
| 1 | `Overview – Smart Greenhouse on CoreIOT` |
| 2 | `T06 – ESP-NOW: soil node → hub` |
| 3 | `T04 + T07 – TinyML on the hub + hub web page` |
| 4 | `T05 – Data tool: record, label, train, export` |
| 5 | `T08 + T15 – Gateway → CoreIOT (one device per pot)` |
| 6 | `T09 + T10 – Moisture forecast + gateway web page` |
| 7 | `T01 – Tasmota: fan, grow light and rules on the board` |
| 8 | `T11 + T12 – Dashboard + rule chain (automatic watering)` |
| 9 | `T13 – Heat alarm + Telegram notification` |
| 10 | `T14 – Firmware update over the air (OTA)` |

### Real-life picture-in-picture (only while it is being talked about)
- Use the phone clips **only during the sentences that talk about the physical hardware**, for example:
  - clip 1, the "real setup" part;
  - clip 2, "when I pull the probe out";
  - clip 3: **confirmed by the user**, two phone clips belong here:
    - the clip where the user **holds the soil probe** and the hub's prediction changes to **OK** → shot 4
      ("After the pot is watered, the next prediction changes by itself");
    - the clip where the user **presses Light and Fan on the hub web page** and they switch on → shot 5
      (the hub web page, T07, "…has buttons for the relays").
  - clip 6, a button switching the fan or the LEDs;
  - clip 7, "when I cover the sensor, the light turns on" and the fan from the dashboard;
  - clip 8, "when I pull the probe out … the pump";
  - clip 10, the board restarting.

  Match them using your descriptions from `work/phone_clips.md`. A phone clip can be skipped if nothing fits,
  and one can be used twice if it clearly fits both. **Put the planned placements in a table in
  `work/pip_plan.md` and show it to the user before rendering.**
- Placement: **bottom-right corner**, width **30 %** of the frame, 24 px from the right and bottom edges,
  2 px white border. Keep its aspect ratio (portrait clips stay portrait; then use about 22 % width).
- Show it from the start of the matching sentence to its end, plus 0.5 s. Fade in and out over 0.3 s.
- Use the part of the phone clip where the action happens (for example the LEDs turning on), not its start.
- **Muted**: the voice-over is the only sound.
- HDR iPhone clips: if ffprobe shows `color_transfer=arib-std-b67` or `smpte2084`, tone-map to SDR BT.709,
  otherwise they look washed out:
  `zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p`.
  Rotation is applied automatically by ffmpeg; check one frame anyway.

## 7. Step 5: join and export

1. Render each section separately to `work/section_NN.mp4`, all with the **same** settings: resolution of the
   OBS recordings (probably 1920×1080), 30 fps, H.264 `-crf 20 -preset medium`, `yuv420p`, AAC 48 kHz
   192 kb/s stereo.
2. Between sections: a 0.4 s fade through black (`xfade=transition=fadeblack` + `acrossfade`), or plain cuts
   if xfade gets complicated. Same choice everywhere.
3. Join in the order 1, 2, 3, …, 10, end card →
   `D:\Downloads\smart-greenhouse\videos\final\greenhouse_demo.mp4`.
4. Write `D:\Downloads\smart-greenhouse\videos\final\chapters.txt` with the **start time of every section** and
   its title, for example `02:47  T05 – Data tool: record, label, train, export`. The course needs video
   timestamps as evidence for each T-code, so this list goes into the report.
5. Length: about 11–13 minutes is fine. The user has said going over 10 minutes is OK.

## 8. Final checks (report them to the user)

- Watch the first and last 3 s of every section: no OBS window, no Alt-Tab, no taskbar clicks.
- For 3 random sentences per section: the voice matches the screen within about 1 s.
- Every section has its title, and the title matches the table in section 6.
- PiP appears only during hardware sentences, never covers an important part of the screen (if it would hide
  the thing being shown, move it to the bottom-left for that shot), and is muted.
- No section has silent gaps longer than 2 s, except freeze frames that sit under speech.
- Report: final length, file size, the chapter list, and anything you skipped or weren't sure about.
