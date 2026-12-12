# Clip 1 – Intro: the whole system

- **Length:** about 1 min 30 s
- **Edit position:** first clip of the video
- **Record it:** last of all, when board 2 is the soil node and everything is live
- **File name:** `clip01_intro.mp4`

## Before you press F9 (record)

| Get ready | Detail |
| --- | --- |
| Windows **Do Not Disturb** on | no pop-ups in the clip |
| OBS scene | laptop screen + facecam in the bottom-right corner |
| Phone camera on the desk (optional) | second OBS scene "Hardware", or film it separately with the phone |
| Tab 1 | `docs/system_architecture.png` opened full screen (double-click it, then F11 in Photos, or open it in Chrome) |
| Tab 2 | CoreIOT dashboard "Greenhouse", live values showing |
| Tab 3 | VS Code with the Explorer open on the repo root, folders collapsed |
| Boards | both powered, Pot A + Pot B probes in damp soil (40–70 %), not 0 % |

---

## Shot 1 – Greeting (0:00 – 0:12)

**Show:** the architecture diagram, full screen (see the picture at the end of this file).

**Say:**
> "Hello, we are [your names], and this is our IoT course project: a **smart indoor greenhouse** built on
> **CoreIOT**. It measures the soil of two pots, predicts when they need water with an AI model that runs on
> the microcontroller itself, waters automatically, controls a fan and a grow light, and sends alarms to our
> phone."

**Do:** nothing, keep the mouse still.

---

## Shot 2 – Walk through the diagram, bottom to top (0:12 – 0:55)

**Show:** the same diagram. Move the mouse slowly over each box **while** you name it.

| Point at | Say |
| --- | --- |
| **Soil node (Pot B)**, bottom left | "At the bottom are the devices. This **soil node** is an ESP32-S3 board with a soil probe. Every 10 seconds it sends the moisture of Pot B …" |
| **orange ESP-NOW arrow** | "… over **ESP-NOW**, directly board to board, without a router …" |
| **Hub** | "… to the **hub**. The hub also measures Pot A and the light level, and runs a **TinyML model** that classifies each pot as OK, water soon, water now or overwatered. It also has its **own web page**." |
| **Tasmota device** | "On the right is a **Tasmota** device. It switches the fan and the grow light, and runs its own rules on the board." |
| **Gateway** box | "In the middle is our **gateway**, a Python program on this laptop. It runs the MQTT broker that all devices talk to, and forwards everything to CoreIOT using the ThingsBoard **Gateway API**, so every pot shows up as its own device. It also forecasts how many hours until each pot is dry, and has a local web page." |
| **Data tool** | "This is the **data tool** we used to record, label and train the AI model." |
| **CoreIOT** box | "At the top is **CoreIOT**: the dashboard, a rule chain that waters automatically and raises alarms, and **OTA updates** to change the boards' firmware remotely …" |
| **Phone** | "… and alarms arrive on our phone through **Telegram**." |

---

## Shot 3 – The real hardware (0:55 – 1:10)

**Show:** switch OBS to the "Hardware" scene, or cut in a phone clip, showing the desk.

**Point at, in this order:** hub board → its probe in Pot A → soil-node board → its probe in Pot B → the fan and the LEDs.

**Say:**
> "This is the real setup. Our kit uses the OhStem **Yolo:Bit** boards, which have the same ESP32-S3 chip as
> the YoloUNO. This one is the hub with Pot A, this one is the soil node with Pot B. The temperature and
> humidity sensor, the water pump and the water tank weren't available, so those are **simulated** by a
> script that sends exactly the same MQTT messages the real devices would."

**Why say this:** the lecturer will ask anyway; saying it first sounds confident and honest.

---

## Shot 4 – Live dashboard teaser (1:10 – 1:20)

**Show:** back to the laptop scene, CoreIOT dashboard tab.

**Do:** slowly move the mouse across the top row: Pot A moisture → Pot A AI → temperature → inference time.

**Say:**
> "Here it is running live on CoreIOT: both pots, the AI prediction, the climate, and the inference time on
> the board, about 200 microseconds."

---

## Shot 5 – Hand-over to the next clip (1:20 – 1:30)

**Show:** VS Code Explorer, repo root. Hover over the folders as you say them.

**Say:**
> "The code is organised the same way: **firmware** for the boards, **gateway**, **ai** for the data tool,
> and **coreiot** for the dashboard and rule chain. In the next part we follow one reading from the soil
> probe all the way to the cloud, starting with ESP-NOW."

**Do:** stop moving for 2 seconds, then stop recording (F10).

---

## Checklist after recording

- [ ] Names said clearly, no pop-ups visible
- [ ] Every box of the diagram was pointed at
- [ ] "Simulated" parts were mentioned
- [ ] Dashboard showed real, changing values (not 0 %)
- [ ] 2 s of still screen at the start and end

## The diagram to show (`docs/system_architecture.png`)

![System overview](../system_architecture.png)
