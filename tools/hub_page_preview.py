# F07 / T07 (test tool) – run the hub's web page on a PC, fed by the simulator, no board needed.
# Serves firmware/hub/data/index.html unchanged and copies the two endpoints from
# firmware/hub/src/web_server.cpp (/api/state, /api/relay), with data taken from local MQTT.
# So a change to index.html can be checked before flashing (pio run -t uploadfs).
#
#   python tools/simulator.py
#   python -m gateway.main --config gateway/config.yaml   # buttons go hub page -> gateway -> Tasmota
#   python tools/hub_page_preview.py                        # open http://localhost:8080
import argparse
import json
import threading
import time
from pathlib import Path

import paho.mqtt.client as mqtt
from flask import Flask, jsonify, request, send_from_directory

TOPIC = "greenhouse"
DATA_DIR = Path(__file__).resolve().parent.parent / "firmware" / "hub" / "data"
RELAYS = ["pump", "fan", "light", "mister"]
METHODS = {"pump": "setPump", "fan": "setFan", "light": "setLight", "mister": "setMister"}

app = Flask(__name__)
lock = threading.Lock()
start = time.time()
# Same shape as the hub's state; filled from MQTT messages.
pots = {p: {"name": p, "prediction": "none", "confidence": 0, "seq": 0, "lost": 0,
            "received": 0, "fw_version": 0, "seen": None} for p in ("A", "B")}
climate = {}
relays = {r: False for r in RELAYS}
hub = {"fw_version": 0, "inference_us": 0, "tank_empty": False}
client = None


def on_connect(c, userdata, flags, reason, props):
    c.subscribe([("greenhouse/hub/#", 0), (f"tele/{TOPIC}/SENSOR", 0),
                 (f"stat/{TOPIC}/+", 0), ("greenhouse/alarm", 0)])
    print("[mqtt] connected")


def on_message(c, userdata, msg):
    t, body = msg.topic, msg.payload.decode(errors="replace")
    with lock:
        if t.startswith("greenhouse/hub/pot/"):
            p = pots.get(t[-1])
            if p is None:
                return
            d = json.loads(body)
            # Count sequence gaps like espnow_receiver.cpp does (simulated ESP-NOW loss).
            if p["received"] and d["seq"] > p["seq"] + 1:
                p["lost"] += d["seq"] - p["seq"] - 1
            p["received"] += 1
            p.update(moisture=d["moisture"], seq=d["seq"], fw_version=d.get("fw_version", 0),
                     prediction=d.get("prediction", "none"), confidence=d.get("confidence", 0),
                     seen=time.time())
        elif t == "greenhouse/hub/status":
            d = json.loads(body)
            hub["fw_version"] = d.get("fw_version", 0)
            hub["inference_us"] = d.get("inference_us", 0)
        elif t == f"tele/{TOPIC}/SENSOR":
            d = json.loads(body)
            climate["temperature"] = d.get("SHT3X", {}).get("Temperature")
            climate["humidity"] = d.get("SHT3X", {}).get("Humidity")
            climate["light"] = d.get("BH1750", {}).get("Illuminance")
        elif t.startswith(f"stat/{TOPIC}/POWER") and t[-1].isdigit():
            n = int(t[-1])
            if 1 <= n <= 4:
                relays[RELAYS[n - 1]] = body == "ON"
        elif t == "greenhouse/alarm":
            hub["tank_empty"] = body == "tank_empty"


@app.get("/")
def index():
    return send_from_directory(DATA_DIR, "index.html")


@app.get("/api/state")
def state():
    with lock:
        out_pots = []
        for p in pots.values():
            o = {k: v for k, v in p.items() if k != "seen"}
            if p["seen"]:
                o["age_s"] = int(time.time() - p["seen"])
            # "rate" (%/h) is computed on the real hub from its 30-min buffer; the simulator
            # doesn't send it, so the page shows "–" here.
            out_pots.append(o)
        doc = {"pots": out_pots, "relays": dict(relays), "tank_empty": hub["tank_empty"],
               "mqtt": client.is_connected(), "fw_version": hub["fw_version"],
               "model_version": "sim", "inference_us": hub["inference_us"],
               "uptime_s": int(time.time() - start)}
        doc.update({k: v for k, v in climate.items() if v is not None})
    return jsonify(doc)


@app.post("/api/relay")
def relay():
    # Same contract as the hub: POST /api/relay?name=pump&on=1 -> greenhouse/hub/cmd
    name, on = request.args.get("name"), request.args.get("on")
    if name is None or on is None:
        return "need name and on", 400
    if name not in METHODS:
        return "unknown relay", 404
    cmd = {"method": METHODS[name], "params": on == "1"}
    client.publish("greenhouse/hub/cmd", json.dumps(cmd))
    print(f"[web] {cmd} -> gateway")
    return jsonify(queued=True)


def main():
    global client
    ap = argparse.ArgumentParser(description="Hub web page on a PC, fed by local MQTT")
    ap.add_argument("--host", default="localhost", help="local MQTT broker")
    ap.add_argument("--port", type=int, default=1883)
    ap.add_argument("--web-port", type=int, default=8080)
    args = ap.parse_args()

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="hub-page-preview")
    client.on_connect, client.on_message = on_connect, on_message
    client.connect_async(args.host, args.port)
    client.loop_start()
    app.run(host="0.0.0.0", port=args.web_port)


if __name__ == "__main__":
    main()
