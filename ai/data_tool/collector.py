# F03 / T05 – record training data from the local MQTT broker (real devices or the simulator).
# Writes one row per pot per minute: ts, pot, moisture, temperature, humidity, light, pump_on.
#   python -m ai.data_tool.collector ai/data/raw.csv
import csv
import json
import os
import sys
import threading
import time

import paho.mqtt.client as mqtt

from ai.data_tool.common import RAW_COLUMNS


class Collector:
    def __init__(self, path, host="localhost", port=1883, period_s=60):
        self.path, self.period_s = path, period_s
        self.pots = {}            # "A" -> latest moisture
        self.climate = {}
        self.pump_ran = False     # pump turned on since the last row
        self.rows_written = 0
        self.running = False
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="greenhouse-collector")
        self.client.on_connect = lambda c, *a: c.subscribe(
            [("greenhouse/hub/pot/+", 0), ("tele/greenhouse/SENSOR", 0), ("stat/greenhouse/POWER1", 0)])
        self.client.on_message = self.on_message
        self.host, self.port = host, port

    def on_message(self, client, userdata, msg):
        try:
            if msg.topic.startswith("greenhouse/hub/pot/"):
                self.pots[msg.topic.rsplit("/", 1)[1].upper()] = json.loads(msg.payload)["moisture"]
            elif msg.topic.endswith("SENSOR"):
                d = json.loads(msg.payload)
                new = {"temperature": d.get("SHT3X", {}).get("Temperature"),
                       "humidity": d.get("SHT3X", {}).get("Humidity"),
                       "light": d.get("BH1750", {}).get("Illuminance")}
                # Merge: the real hub sends only light, the simulator only temp/humidity.
                self.climate.update({k: v for k, v in new.items() if v is not None})
            elif msg.payload.decode().upper() == "ON":     # POWER1 = pump
                self.pump_ran = True
        except (ValueError, KeyError):
            pass

    def write_rows(self):
        if not self.pots or len(self.climate) < 3:
            return  # wait until we have both soil and climate data
        new = not os.path.exists(self.path)
        with open(self.path, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(RAW_COLUMNS)
            now = int(time.time())
            for pot, m in sorted(self.pots.items()):
                w.writerow([now, pot, m, self.climate["temperature"], self.climate["humidity"],
                            self.climate["light"], int(self.pump_ran)])
                self.rows_written += 1
        self.pump_ran = False

    def loop(self):
        while self.running:
            time.sleep(self.period_s)
            self.write_rows()

    def start(self):
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        self.running = True
        self.client.connect(self.host, self.port)
        self.client.loop_start()
        threading.Thread(target=self.loop, daemon=True).start()

    def stop(self):
        self.running = False
        self.client.loop_stop()
        self.client.disconnect()


if __name__ == "__main__":
    c = Collector(sys.argv[1] if len(sys.argv) > 1 else "ai/data/raw.csv")
    c.start()
    print("recording, Ctrl+C to stop")
    try:
        while True:
            time.sleep(10)
            print(f"{c.rows_written} rows")
    except KeyboardInterrupt:
        c.stop()
